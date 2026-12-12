from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Exam, SessionStatus, StudySession, User
from app.schemas import ExamCreate, ExamResponse, ExamUpdate, MonsterStateSchema
from app.security import (
    get_current_user
)
from app.game_rules import calculate_monster_state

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

@router.get("/{exam_id}", response_model=ExamResponse)
def get_exam(exam_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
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
def delete_exam(exam_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exam = db.scalar(select(Exam).where(Exam.id == exam_id, Exam.user_id == user.id))
    if not exam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Esame non trovato")

    db.delete(exam)
    db.commit()

@router.patch("/{exam_id}", response_model=ExamResponse)
def update_exam(exam_id: int, exam_data: ExamUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exam = db.scalar(select(Exam).where(Exam.id == exam_id, Exam.user_id == user.id))
    if not exam:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Esame non trovato")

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
    if exam_data.passed is True and exam_data.grade is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bisogna specificare un voto se l'esame è stato superato")

    if exam_data.passed is True and exam_data.grade is not None and exam_data.grade != 30 and exam_data.honors is True:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Non si può avere lode se il voto non è 30")

    if exam_data.passed is True:
        exam.passed_at = func.now()
    
    studied_minutes = db.scalar(
        select(func.coalesce(func.sum(StudySession.study_minutes), 0))
        .where(StudySession.exam_id == exam.id, StudySession.status == SessionStatus.COMPLETED)
    )
    if studied_minutes is None:
        studied_minutes = 0

    db.commit()
    db.refresh(exam)
    return to_exam_response(exam, studied_minutes, user.minutes_per_hp)