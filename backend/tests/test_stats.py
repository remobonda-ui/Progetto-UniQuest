from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.models import Exam, SessionStatus, StudySession, User
from app.routers.stats import router as stats_router
from app.security import get_current_user


def make_test_client(current_user: User, db_session: Session) -> TestClient:
    app = FastAPI()
    app.include_router(stats_router)

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    def override_get_current_user():
        return current_user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user
    return TestClient(app)


def create_session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


def make_user(username: str, email: str) -> User:
    return User(
        username=username,
        email=email,
        password_hash="hashed_test_password",
    )


def test_get_stats_empty_user():
    SessionLocal = create_session_factory()
    with SessionLocal() as db:
        user = make_user("alice", "alice@example.com")
        db.add(user)
        db.commit()
        db.refresh(user)

        client = make_test_client(user, db)
        response = client.get("/api/stats")

        assert response.status_code == 200
        assert response.json() == {
            "total_minutes": 0,
            "per_exam": [],
        }


def test_get_stats_sums_only_completed_sessions_for_current_user():
    SessionLocal = create_session_factory()
    with SessionLocal() as db:
        user = make_user("alice", "alice@example.com")
        other_user = make_user("bob", "bob@example.com")
        db.add_all([user, other_user])
        db.commit()
        db.refresh(user)
        db.refresh(other_user)

        exam_analisi = Exam(user_id=user.id, name="Analisi 1", cfu=12)
        exam_fisica = Exam(user_id=user.id, name="Fisica 1", cfu=9)
        other_exam = Exam(user_id=other_user.id, name="Basi di Dati", cfu=9)
        db.add_all([exam_analisi, exam_fisica, other_exam])
        db.commit()
        db.refresh(exam_analisi)
        db.refresh(exam_fisica)
        db.refresh(other_exam)

        db.add_all([
            StudySession(
                user_id=user.id,
                exam_id=exam_analisi.id,
                study_minutes=45,
                status=SessionStatus.COMPLETED,
            ),
            StudySession(
                user_id=user.id,
                exam_id=exam_analisi.id,
                study_minutes=30,
                status=SessionStatus.COMPLETED,
            ),
            StudySession(
                user_id=user.id,
                exam_id=exam_analisi.id,
                study_minutes=60,
                status=SessionStatus.INTERRUPTED,
            ),
            StudySession(
                user_id=other_user.id,
                exam_id=other_exam.id,
                study_minutes=120,
                status=SessionStatus.COMPLETED,
            ),
        ])
        db.commit()

        client = make_test_client(user, db)
        response = client.get("/api/stats")

        assert response.status_code == 200
        assert response.json() == {
            "total_minutes": 75,
            "per_exam": [
                {
                    "exam_id": exam_analisi.id,
                    "name": "Analisi 1",
                    "minutes": 75,
                },
                {
                    "exam_id": exam_fisica.id,
                    "name": "Fisica 1",
                    "minutes": 0,
                },
            ],
        }


def test_get_stats_handles_null_study_minutes():
    SessionLocal = create_session_factory()
    with SessionLocal() as db:
        user = make_user("alice", "alice@example.com")
        db.add(user)
        db.commit()
        db.refresh(user)

        exam = Exam(user_id=user.id, name="Elettrotecnica", cfu=6)
        db.add(exam)
        db.commit()
        db.refresh(exam)

        db.add_all([
            StudySession(
                user_id=user.id,
                exam_id=exam.id,
                study_minutes=None,
                status=SessionStatus.COMPLETED,
            ),
            StudySession(
                user_id=user.id,
                exam_id=exam.id,
                study_minutes=25,
                status=SessionStatus.COMPLETED,
            ),
        ])
        db.commit()

        client = make_test_client(user, db)
        response = client.get("/api/stats")

        assert response.status_code == 200
        assert response.json() == {
            "total_minutes": 25,
            "per_exam": [
                {
                    "exam_id": exam.id,
                    "name": "Elettrotecnica",
                    "minutes": 25,
                }
            ],
        }

