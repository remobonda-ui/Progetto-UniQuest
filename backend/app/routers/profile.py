from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Exam, User, UserBadge
from app.schemas import BadgeResponse, UserProfileResponse, UserSettingsUpdate
from app.security import (
    get_current_user
)

router = APIRouter(prefix="/api/profile", tags=["Profile"])

@router.get("", response_model=UserProfileResponse)
def get_user_profile(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    exams = db.execute(
        select(Exam).where(Exam.user_id == user.id)
    ).scalars().all()

    total_exams = len(exams)
    passed_exams = sum(1 for exam in exams if exam.passed)


    badges = db.execute(
        select(UserBadge.code).where(UserBadge.user_id == user.id)
    ).scalars().all()
    badges = list(set(badges))

    return UserProfileResponse(
        id=user.id,
        username=user.username,
        current_streak=user.current_streak,
        best_streak=user.best_streak,
        minutes_per_hp=user.minutes_per_hp,
        total_exams=total_exams,
        passed_exams=passed_exams,
        last_study_at=user.last_study_at,
        unlocked_badges=badges

    )

@router.patch("/settings", response_model=UserProfileResponse)
def update_user_settings(
    settings: UserSettingsUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user.minutes_per_hp = settings.minutes_per_hp
    db.commit()
    db.refresh(user)

    exams = db.execute(
        select(Exam).where(Exam.user_id == user.id)
    ).scalars().all()

    total_exams = len(exams)
    passed_exams = sum(1 for exam in exams if exam.passed)

    badges = db.execute(
        select(UserBadge.code).where(UserBadge.user_id == user.id)
    ).scalars().all()
    badges = list(set(badges))

    return UserProfileResponse(
        id=user.id,
        username=user.username,
        current_streak=user.current_streak,
        best_streak=user.best_streak,
        minutes_per_hp=user.minutes_per_hp,
        total_exams=total_exams,
        passed_exams=passed_exams,
        last_study_at=user.last_study_at,
        unlocked_badges=badges
    )


@router.get("/badges", response_model=list[BadgeResponse])
def get_user_badges(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    badges = db.execute(
        select(UserBadge).where(UserBadge.user_id == user.id)
    ).scalars().all()

    return [BadgeResponse(id=badge.id, code=badge.code, earned_at=badge.earned_at) for badge in badges]