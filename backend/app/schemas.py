from pydantic import BaseModel, ConfigDict , EmailStr, Field, field_validator
from datetime import date, datetime
from typing import Literal
from app.config import MIN_MINUTES_PER_HP

class RegisterIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    email: EmailStr
    password: str

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("La password deve avere almeno 8 caratteri")
        if v.isalnum():
            raise ValueError("La password deve contenere almeno un carattere speciale")
        return v


class LoginIn(BaseModel):
    email: EmailStr
    password: str

class UserOut(BaseModel):
    id: int
    username: str
    email: str

    model_config = {"from_attributes": True}

    
MonsterStatus = Literal["da_affrontare", "indebolito", "sconfitto"]


class MonsterStateSchema(BaseModel):
    max_hp: int = Field(..., ge=1)
    current_hp: int = Field(..., ge=0)
    status: MonsterStatus


class ExamBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    cfu: int = Field(..., ge=1, le=30)


class ExamCreate(ExamBase):
    pass


class ExamUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    cfu: int | None = Field(default=None, ge=1, le=30)
    is_passed: bool | None = None


class ExamResponse(ExamBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    is_passed: bool
    monster_state: MonsterStateSchema


class StudySessionCreate(BaseModel):
    exam_id: int = Field(..., gt=0)
    completed_minutes: int = Field(..., gt=0, le=1440)
    session_date: date | None = None


class StudySessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    exam_id: int
    completed_minutes: int
    daggers_earned: int = Field(..., ge=0)
    session_date: date
    created_at: datetime


class StudySessionLogResult(BaseModel):
    session: StudySessionResponse
    exam: ExamResponse
    current_streak: int = Field(..., ge=0)
    best_streak: int = Field(..., ge=0)
    newly_unlocked_badges: list[str] = Field(default_factory=list)


class UserSettingsUpdate(BaseModel):
    minutes_per_hp: int = Field(..., ge=MIN_MINUTES_PER_HP, le=60)


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    minutes_per_hp: int
    current_streak: int
    best_streak: int
    last_study_date: date | None = None
    unlocked_badges: list[str] = Field(default_factory=list)