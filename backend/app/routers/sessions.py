from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from app.config import SESSION_MINUTES_TOLERANCE, MIN_STUDY_MINUTES
from app.database import get_db
from app.game_rules import evaluate_streak_badges, evaluate_study_time_badges, update_streak
from app.models import Exam, StudySession, User, SessionStatus, UserBadge
from app.routers.exams import to_exam_response
from app.schemas import ExamId, StudySessionStart, StudySessionResponse, StudySessionEnd, StudySessionLogResult
from app.security import get_current_user

router = APIRouter(prefix="/api/sessions", tags=["Sessions"])

ROME = ZoneInfo("Europe/Rome")

def _session_minutes_error(
    study_minutes: int,
    break_minutes: int,
    planned_study_minutes: int,
    planned_break_minutes: int,
    started_at: datetime,
    now: datetime,
) -> str | None:
    if study_minutes > planned_study_minutes:
        return "I minuti di studio non possono superare il tempo impostato."
    if break_minutes > planned_break_minutes:
        return "I minuti di pausa non possono superare il tempo impostato."
    if break_minutes > 0 and study_minutes < planned_study_minutes:
        return "Non è possibile registrare una pausa prima di completare il tempo di studio impostato."
    elapsed_minutes = (now - started_at).total_seconds() / 60
    if study_minutes + break_minutes > elapsed_minutes + SESSION_MINUTES_TOLERANCE:
        return "I minuti di studio e pausa non sono coerenti con il tempo trascorso."
    return None


def are_session_minutes_valid(
    study_minutes: int,
    break_minutes: int,
    planned_study_minutes: int,
    planned_break_minutes: int,
    started_at: datetime,
    now: datetime,
) -> bool:
    return (
        _session_minutes_error(
            study_minutes,
            break_minutes,
            planned_study_minutes,
            planned_break_minutes,
            started_at,
            now,
        )
        is None
    )

@router.get("/active", response_model=StudySessionResponse)
def get_active_session(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    active_session = db.execute(
        select(StudySession).where(
            StudySession.user_id == user.id,
            StudySession.status == SessionStatus.ACTIVE
        )
    ).scalar_one_or_none()

    if not active_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nessuna sessione attiva trovata."
        )

    return active_session

@router.get("/{exam_id}", response_model=list[StudySessionResponse])
def get_sessions_by_exam(exam_id: ExamId, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    exam = db.execute(
        select(Exam).where(Exam.id == exam_id, Exam.user_id == user.id)
    ).scalar_one_or_none()

    if not exam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Esame non trovato"
        )

    sessions = db.execute(
        select(StudySession).where(
            StudySession.exam_id == exam_id,
            StudySession.user_id == user.id
        ).order_by(StudySession.started_at.desc())
    ).scalars().all()

    return sessions

@router.get("", response_model=list[StudySessionResponse])
def get_all_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sessions = db.execute(
        select(StudySession).where(
            StudySession.user_id == user.id
        ).order_by(StudySession.started_at.desc())
    ).scalars().all()

    return sessions

@router.post("/start", response_model=StudySessionResponse, status_code=201)
def create_session(
    session_data: StudySessionStart,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    exam = db.execute(
        select(Exam).where(Exam.id == session_data.exam_id, Exam.user_id == user.id)
    ).scalar_one_or_none()

    if not exam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Esame non trovato"
        )

    if exam.passed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Non è possibile avviare una sessione per un esame già superato."
        )

    active_session = db.execute(
        select(StudySession).where(
            StudySession.user_id == user.id,
            StudySession.status == SessionStatus.ACTIVE
        )
    ).scalar_one_or_none()

    if active_session:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="L'utente ha già una sessione attiva."
        )

    new_session = StudySession(
        exam_id=session_data.exam_id,
        user_id=user.id,
        planned_study_minutes=session_data.planned_study_minutes,
        planned_break_minutes=session_data.planned_break_minutes,
        study_minutes=0,
        break_minutes=0,
        status=SessionStatus.ACTIVE
    )
    db.add(new_session)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="L'utente ha già una sessione attiva."
        )
    db.refresh(new_session)

    return StudySessionResponse.model_validate(new_session)

@router.post("/end", response_model=StudySessionLogResult)
def end_session(
    session_data: StudySessionEnd,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    active_session = db.execute(
        select(StudySession).where(
            StudySession.user_id == user.id,
            StudySession.status == SessionStatus.ACTIVE
        ).with_for_update()
    ).scalar_one_or_none()

    if not active_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nessuna sessione attiva trovata."
        )

    now = datetime.now(timezone.utc)

    validation_error = _session_minutes_error(
        session_data.study_minutes,
        session_data.break_minutes,
        active_session.planned_study_minutes,
        active_session.planned_break_minutes,
        active_session.started_at,
        now,
    )
    if validation_error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=validation_error,
        )

    active_session.study_minutes = session_data.study_minutes
    active_session.break_minutes = session_data.break_minutes
    active_session.ended_at = now
    if session_data.study_minutes >= MIN_STUDY_MINUTES:
        active_session.status = SessionStatus.COMPLETED
    else:
        active_session.status = SessionStatus.INTERRUPTED

    new_badges = []
    if active_session.status == SessionStatus.COMPLETED:
        last_study_day = user.last_study_at.astimezone(ROME).date() if user.last_study_at else None
        user.current_streak = update_streak(last_study_day, user.current_streak, today=now.astimezone(ROME).date())
        user.best_streak = max(user.best_streak, user.current_streak)
        user.last_study_at = now

        db.flush()
        total_study_minutes = db.scalar(
            select(func.coalesce(func.sum(StudySession.study_minutes), 0))
            .where(StudySession.user_id == user.id, StudySession.status == SessionStatus.COMPLETED)
        )
        unlocked_badges = set(db.scalars(select(UserBadge.code).where(UserBadge.user_id == user.id)))
        new_badges = (
            evaluate_streak_badges(user.current_streak, unlocked_badges)
            + evaluate_study_time_badges(total_study_minutes, unlocked_badges)
        )
        db.add_all([UserBadge(user_id=user.id, code=code) for code in new_badges])

    db.commit()
    db.refresh(active_session)

    exam = db.get(Exam, active_session.exam_id)
    studied_minutes = db.scalar(
        select(func.coalesce(func.sum(StudySession.study_minutes), 0))
        .where(StudySession.exam_id == exam.id, StudySession.status == SessionStatus.COMPLETED)
    )

    return StudySessionLogResult(
        session=StudySessionResponse.model_validate(active_session),
        exam=to_exam_response(exam, studied_minutes, user.minutes_per_hp),
        current_streak=user.current_streak,
        best_streak=user.best_streak,
        newly_unlocked_badges=new_badges,
    )