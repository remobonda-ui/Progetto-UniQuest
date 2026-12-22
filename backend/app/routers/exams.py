from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Exam, SessionStatus, StudySession, User, UserBadge
from app.schemas import ExamCreate, ExamId, ExamResponse, ExamUpdate, ExamUpdateResponse, GradeAverageResponse, MonsterStateSchema
from app.security import (
    get_current_user
)
from app.game_rules import calcola_medie, calculate_monster_state, evaluate_passed_exam_badges

router = APIRouter(prefix="/api/exams", tags=["Exams"])

def to_exam_response(exam: Exam, studied_minutes: int, minutes_per_hp: int) -> ExamResponse:
    max_hp, current_hp, status = calculate_monster_state(
        cfu=exam.cfu,
        completed_minutes=studied_minutes,
        is_passed=exam.passed,
        minutes_per_hp=minutes_per_hp,
    )
    return ExamResponse(
        id=exam.id,
        user_id=exam.user_id,
        name=exam.name,
        cfu=exam.cfu,
        passed=exam.passed,
        grade=exam.grade,
        honors=exam.honors,
        monster_state=MonsterStateSchema(max_hp=max_hp, current_hp=current_hp, status=status),
    )

@router.get("", response_model=list[ExamResponse])
def list_exams(user: User = Depends(get_current_user), db: Session = Depends(get_db)):

    rows = db.execute(
        select(Exam, func.coalesce(func.sum(StudySession.study_minutes), 0))
        .outerjoin(
            StudySession,
            (StudySession.exam_id == Exam.id) & (StudySession.status == SessionStatus.COMPLETED),
        )
        .where(Exam.user_id == user.id)
        .group_by(Exam.id)
        .order_by(Exam.id)
    ).all()

    return [to_exam_response(exam, minutes, user.minutes_per_hp) for exam, minutes in rows]

@router.post("", response_model=ExamResponse, status_code=201)
def create_exam(exam_data: ExamCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exam = Exam(
        user_id=user.id,
        name=exam_data.name,
        cfu=exam_data.cfu
    )

    db.add(exam)
    db.commit()
    db.refresh(exam)

    return to_exam_response(exam, 0, user.minutes_per_hp)

@router.get("/medie", response_model=GradeAverageResponse)
def get_averages(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_user_grade_averages(db=db, user_id=current_user.id)


@router.get("/{exam_id}", response_model=ExamResponse)
def get_exam(exam_id: ExamId, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exam = db.scalar(select(Exam).where(Exam.id == exam_id, Exam.user_id == user.id))
    if not exam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Esame non trovato")

    studied_minutes = db.scalar(
        select(func.coalesce(func.sum(StudySession.study_minutes), 0))
        .where(StudySession.exam_id == exam.id, StudySession.status == SessionStatus.COMPLETED)
    )
    if studied_minutes is None:
        studied_minutes = 0

    return to_exam_response(exam, studied_minutes, user.minutes_per_hp)

@router.delete("/{exam_id}", status_code=204)
def delete_exam(exam_id: ExamId, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exam = db.scalar(select(Exam).where(Exam.id == exam_id, Exam.user_id == user.id))
    if not exam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Esame non trovato")

    db.delete(exam)
    db.commit()



@router.patch("/{exam_id}", response_model=ExamUpdateResponse)
def update_exam(exam_id: ExamId, exam_data: ExamUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exam = db.scalar(select(Exam).where(Exam.id == exam_id, Exam.user_id == user.id))
    if not exam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Esame non trovato")

    was_passed = exam.passed

    if exam_data.name is not None:
        exam.name = exam_data.name
    if exam_data.cfu is not None:
        exam.cfu = exam_data.cfu
    if exam_data.passed is not None:
        exam.passed = exam_data.passed
    if exam_data.grade is not None:
        exam.grade = exam_data.grade
    if exam_data.honors is not None:
        exam.honors = exam_data.honors

    if exam_data.passed is False:
        exam.grade = None
        exam.honors = False
        exam.passed_at = None

    if exam.passed and exam.grade is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bisogna specificare un voto se l'esame è stato superato")
    if not exam.passed and (exam.grade is not None or exam.honors):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Voto e lode si possono inserire solo per un esame superato")
    if exam.honors and exam.grade != 30:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Non si può avere lode se il voto non è 30")

    new_badges = []
    if exam.passed and not was_passed:
        exam.passed_at = func.now()
        unlocked_badges = set(db.scalars(select(UserBadge.code).where(UserBadge.user_id == user.id)))
        new_badges = evaluate_passed_exam_badges(unlocked_badges)
        db.add_all([UserBadge(user_id=user.id, code=code) for code in new_badges])

    studied_minutes = db.scalar(
        select(func.coalesce(func.sum(StudySession.study_minutes), 0))
        .where(StudySession.exam_id == exam.id, StudySession.status == SessionStatus.COMPLETED)
    )

    if studied_minutes is None:
        studied_minutes = 0

    db.commit()
    db.refresh(exam)
    return ExamUpdateResponse(
        **to_exam_response(exam, studied_minutes, user.minutes_per_hp).model_dump(),
        newly_unlocked_badges=new_badges,
    )

def get_user_grade_averages(db: Session, user_id: int) -> dict:
    stmt = select(Exam).where(Exam.user_id == user_id)
    exams = db.scalars(stmt).all()

    exam_dicts = [
        {
            "cfu": exam.cfu,
            "grade": exam.grade,
            "passed": exam.passed,
            "honors": exam.honors,
        }
        for exam in exams
    ]

    return calcola_medie(exam_dicts)