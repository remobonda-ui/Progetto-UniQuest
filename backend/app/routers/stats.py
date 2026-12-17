from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Exam, SessionStatus, StudySession, User
from app.schemas import StatsResponse
from app.security import get_current_user

router = APIRouter(prefix="/api/stats", tags=["stats"])


@router.get("", response_model=StatsResponse)
def get_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exams = db.scalars(
        select(Exam).where(Exam.user_id == current_user.id)
    ).all()

    sessions = db.scalars(
        select(StudySession)
        .where(StudySession.user_id == current_user.id)
        .where(StudySession.status == SessionStatus.COMPLETED)
    ).all()

    minutes_per_exam = {exam.id: 0 for exam in exams}
    for session in sessions:
        if session.exam_id in minutes_per_exam:
            minutes_per_exam[session.exam_id] += session.study_minutes or 0

    per_exam = [
        {
            "exam_id": exam.id,
            "name": exam.name,
            "minutes": minutes_per_exam[exam.id],
        }
        for exam in exams
    ]

    return {
        "total_minutes": sum(minutes_per_exam.values()),
        "per_exam": per_exam,
    }
