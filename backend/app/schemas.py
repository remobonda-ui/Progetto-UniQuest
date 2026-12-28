from pydantic import BaseModel, ConfigDict , EmailStr, Field, field_validator
from datetime import datetime
from typing import Annotated, Literal
from app.config import (
    MAX_BREAK_MINUTES,
    MAX_MINUTES_PER_HP,
    MAX_STUDY_MINUTES,
    MIN_BREAK_MINUTES,
    MIN_MINUTES_PER_HP,
    MIN_STUDY_MINUTES,
)
from app.models import SessionStatus

MAX_DB_INTEGER = 2**31 - 1

ExamId = Annotated[int, Field(ge=1, le=MAX_DB_INTEGER)]


def clean_name(v: str) -> str:
    stripped = v.strip()
    if not stripped:
        raise ValueError("Campo obbligatorio")
    return stripped


class RegisterIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    email: EmailStr
    password: str

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str) -> str:
        return clean_name(v)

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("La password deve avere almeno 8 caratteri")
        if all(ch.isalnum() or ch.isspace() for ch in v):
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

    
MonsterStatus = Literal["vivo", "indebolito", "sconfitto"]


class MonsterStateSchema(BaseModel):
    max_hp: int = Field(..., ge=1)
    current_hp: int = Field(..., ge=0)
    status: MonsterStatus


class ExamBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    cfu: int = Field(..., ge=1, le=30)


class ExamCreate(ExamBase):
    @field_validator("name")
    @classmethod
    def check_name(cls, v: str) -> str:
        return clean_name(v)


class ExamUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    cfu: int | None = Field(default=None, ge=1, le=30)
    passed: bool | None = None
    grade: int | None = Field(default=None, ge=18, le=30)
    honors: bool | None = None

    @field_validator("name")
    @classmethod
    def check_name(cls, v: str | None) -> str | None:
        return None if v is None else clean_name(v)


class ExamResponse(ExamBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    passed: bool
    grade: int | None = None
    honors: bool = False
    monster_state: MonsterStateSchema


class ExamUpdateResponse(ExamResponse):
    newly_unlocked_badges: list[str] = Field(default_factory=list)


class StudySessionStart(BaseModel):
    exam_id: ExamId
    planned_study_minutes: int = Field(..., ge=MIN_STUDY_MINUTES, le=MAX_STUDY_MINUTES)
    planned_break_minutes: int = Field(..., ge=MIN_BREAK_MINUTES, le=MAX_BREAK_MINUTES)

class StudySessionEnd(BaseModel):
    study_minutes: int = Field(..., ge=0, le=1440)
    break_minutes: int = Field(default=0, ge=0, le=1440)


class StudySessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    exam_id: int
    started_at: datetime
    ended_at: datetime | None = None
    planned_study_minutes: int
    planned_break_minutes: int
    study_minutes: int
    break_minutes: int
    status: SessionStatus


class StudySessionLogResult(BaseModel):
    session: StudySessionResponse
    exam: ExamResponse
    current_streak: int = Field(..., ge=0)
    best_streak: int = Field(..., ge=0)
    newly_unlocked_badges: list[str] = Field(default_factory=list)


class UserSettingsUpdate(BaseModel):
    minutes_per_hp: int = Field(..., ge=MIN_MINUTES_PER_HP, le=MAX_MINUTES_PER_HP)


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    minutes_per_hp: int
    current_streak: int
    best_streak: int
    last_study_at: datetime | None = None
    total_exams: int
    passed_exams: int
    unlocked_badges: list[str] = Field(default_factory=list)

class BadgeResponse(BaseModel):
    code: str
    name: str
    description: str
    unlocked: bool
    earned_at: datetime | None = None


class StoredExamResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    cfu: int

class GradeAverageResponse(BaseModel):
    arithmetic_average: float | None = None
    weighted_average: float | None = None
    passed_exams_count: int = 0
    earned_cfu: int = 0
    honors_count: int = 0


class ExamStudyMinutes(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    exam_id: int
    name: str
    minutes: int


class StatsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_minutes: int
    per_exam: list[ExamStudyMinutes]