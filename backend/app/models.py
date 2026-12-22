from sqlalchemy import CheckConstraint, ForeignKey, Index, String, DateTime, UniqueConstraint, func, text
from sqlalchemy.orm import Mapped, mapped_column , Session
from app.database import Base
from datetime import datetime
import enum
from sqlalchemy import Enum as SAEnum , func, select
from app.config import (
    DEFAULT_BREAK_MINUTES,
    DEFAULT_STUDY_MINUTES,
    MAX_BREAK_MINUTES,
    MAX_MINUTES_PER_HP,
    MAX_STUDY_MINUTES,
    MIN_BREAK_MINUTES,
    MIN_MINUTES_PER_HP,
    MIN_STUDY_MINUTES,
    MINUTES_PER_HP,
)

class SessionStatus(str, enum.Enum):
    ACTIVE = "attiva"
    COMPLETED = "completata"
    INTERRUPTED = "interrotta"

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    last_study_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    minutes_per_hp: Mapped[int] = mapped_column(nullable=False, default=MINUTES_PER_HP)
    current_streak: Mapped[int] = mapped_column(nullable=False, default=0)
    best_streak: Mapped[int] = mapped_column(nullable=False, default=0)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        CheckConstraint("minutes_per_hp BETWEEN {} AND {}".format(MIN_MINUTES_PER_HP, MAX_MINUTES_PER_HP), name="ck_user_minutes_per_hp"),
    )

class Exam(Base):
    __tablename__ = "exams"

    __table_args__ = (
        CheckConstraint("cfu BETWEEN 1 AND 30", name="ck_exam_cfu"),
        CheckConstraint("grade IS NULL OR grade BETWEEN 18 AND 30", name="ck_exam_grade"),
        CheckConstraint("NOT honors OR grade = 30", name="ck_exam_honors")
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    cfu: Mapped[int] = mapped_column(nullable=False)
    passed: Mapped[bool] = mapped_column(nullable=False, default=False)
    grade: Mapped[int| None] = mapped_column(nullable=True)
    honors: Mapped[bool] = mapped_column(nullable=False, default=False)
    passed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=None, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

class StudySession(Base):
    __tablename__ = "study_sessions"

    __table_args__ = (
        CheckConstraint("study_minutes >= 0", name="ck_study_session_study_minutes"),
        CheckConstraint("break_minutes >= 0", name="ck_study_session_break_minutes"),
        CheckConstraint(
            f"planned_study_minutes BETWEEN {MIN_STUDY_MINUTES} AND {MAX_STUDY_MINUTES}",
            name="ck_study_session_planned_study_minutes",
        ),
        CheckConstraint(
            f"planned_break_minutes BETWEEN {MIN_BREAK_MINUTES} AND {MAX_BREAK_MINUTES}",
            name="ck_study_session_planned_break_minutes",
        ),
        Index(
            "uq_study_sessions_active_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'attiva'"),
            sqlite_where=text("status = 'attiva'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    exam_id: Mapped[int] = mapped_column(ForeignKey("exams.id", ondelete="CASCADE"), nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    ended_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    planned_study_minutes: Mapped[int] = mapped_column(nullable=False, default=DEFAULT_STUDY_MINUTES)
    planned_break_minutes: Mapped[int] = mapped_column(nullable=False, default=DEFAULT_BREAK_MINUTES)
    study_minutes: Mapped[int] = mapped_column(nullable=False, default=0)
    break_minutes: Mapped[int] = mapped_column(nullable=False, default=0)
    status: Mapped[SessionStatus] = mapped_column(
        SAEnum(
            SessionStatus,
            name="session_status",
            values_callable=lambda e: [m.value for m in e],
        ),
        default=SessionStatus.ACTIVE,
    )

class UserBadge(Base):
    __tablename__ = "user_badges"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    earned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("user_id", "code", name="uq_user_badges_user_code"),
    )

class StoredExam(Base):
    __tablename__ = "stored_exams"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    cfu: Mapped[int] = mapped_column(nullable=False)



DEFAULT_STORED_EXAMS: list[tuple[str, int]] = [
    ("Analisi Matematica", 12),
    ("Fisica Generale", 12),
    ("Algoritmi e Strutture Dati", 6),
    ("Basi di Dati", 6),
    ("Sistemi Operativi", 12),
    ("Ingegneria del Software", 12),
]

