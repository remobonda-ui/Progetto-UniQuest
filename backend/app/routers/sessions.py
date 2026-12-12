from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session
from datetime import datetime, timezone

from app.config import SESSION_MINUTES_TOLERANCE, MIN_STUDY_MINUTES
from app.database import get_db
from app.models import Exam, StudySession, User, SessionStatus
from app.schemas import StudySessionStart, StudySessionResponse, StudySessionEnd
from app.security import (
    get_current_user

)

router = APIRouter(prefix="/api/sessions", tags=["Sessions"])

def are_session_minutes_valid(
    study_minutes: int,
    break_minutes: int,
    started_at: datetime,
    now: datetime,
) -> bool:
    elapsed_minutes = (now - started_at).total_seconds() / 60
    return study_minutes + break_minutes <= elapsed_minutes + SESSION_MINUTES_TOLERANCE

@router.post("/active", response_model=StudySessionResponse)
def get_active_session(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    active_session = db.execute(
        select(StudySession).where(
            StudySession.user_id == user.id,
            StudySession.ended_at.is_(None)
        )
    ).scalar_one_or_none()

    if not active_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nessuna sessione attiva trovata."
        )

    return active_session

@router.get("/{exam_id}", response_model=list[StudySessionResponse])
def get_sessions_by_exam(exam_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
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
            StudySession.ended_at.is_(None)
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
        study_minutes=0,
        break_minutes=0,
        status=SessionStatus.ACTIVE
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)

    return StudySessionResponse(
        id=new_session.id,
        exam_id=new_session.exam_id,
        started_at=new_session.started_at,
        study_minutes=new_session.study_minutes,
        break_minutes=new_session.break_minutes,
        status=new_session.status
    )

@router.post("/end", response_model=StudySessionResponse)
def end_session(
    session_data: StudySessionEnd,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    active_session = db.execute(
        select(StudySession).where(
            StudySession.user_id == user.id,
            StudySession.ended_at.is_(None)
        )
    ).scalar_one_or_none()

    if not active_session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Nessuna sessione attiva trovata."
        )

    now = datetime.now(timezone.utc)
    active_session.study_minutes = session_data.study_minutes
    active_session.break_minutes = session_data.break_minutes
    active_session.ended_at = now
    active_session.status = SessionStatus.COMPLETED

    is_valid = are_session_minutes_valid(active_session.study_minutes, active_session.break_minutes, active_session.started_at, now)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="I minuti di studio e pausa non sono coerenti con il tempo trascorso."
        )

    if active_session.study_minutes < MIN_STUDY_MINUTES:
        active_session.status = SessionStatus.INTERRUPTED
    
    db.commit()
    db.refresh(active_session)

    return active_session