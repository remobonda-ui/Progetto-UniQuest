from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Exam, SessionStatus, StudySession, User
from app.schemas import StatsResponse
from app.security import get_current_user

router = APIRouter(prefix="/api/stats", tags=["Stats"])


@router.get("", response_model=StatsResponse)
def get_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.execute(
        select(Exam.id, Exam.name, func.coalesce(func.sum(StudySession.study_minutes), 0))
        .outerjoin(
            StudySession,
            (StudySession.exam_id == Exam.id)
            & (StudySession.user_id == current_user.id)
            & (StudySession.status == SessionStatus.COMPLETED),
        )
        .where(Exam.user_id == current_user.id)
        .group_by(Exam.id, Exam.name)
        .order_by(Exam.id)
    ).all()

    per_exam = [
        {
            "exam_id": exam_id,
            "name": name,
            "minutes": int(minutes),
        }
        for exam_id, name, minutes in rows
    ]

    return {
        "total_minutes": sum(item["minutes"] for item in per_exam),
        "per_exam": per_exam,
    }
