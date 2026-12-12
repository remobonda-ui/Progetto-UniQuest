from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.models import StoredExam
from app.routers.stored_exams import router as stored_exams_router
from app.database import DEFAULT_STORED_EXAMS, seed_stored_exams


def _create_test_session() -> Session:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return TestingSessionLocal()


def _create_test_client(db: Session) -> TestClient:
    app = FastAPI()
    app.include_router(stored_exams_router)

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app)


def test_seed_populates_default_exams_when_empty():
    db = _create_test_session()

    seed_stored_exams(db)

    stored = list(db.scalars(select(StoredExam)).all())
    assert len(stored) == len(DEFAULT_STORED_EXAMS)
    assert [(item.name, item.cfu) for item in stored] == DEFAULT_STORED_EXAMS


def test_seed_does_not_duplicate_when_already_populated():
    db = _create_test_session()
    seed_stored_exams(db)

    seed_stored_exams(db)

    total_rows = db.scalar(select(func.count()).select_from(StoredExam))
    assert total_rows == len(DEFAULT_STORED_EXAMS)


def test_lifespan_runs_seed_on_startup():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    @asynccontextmanager
    async def test_lifespan(app: FastAPI):
        with TestingSessionLocal() as db:
            seed_stored_exams(db)
        yield

    app = FastAPI(lifespan=test_lifespan)
    app.include_router(stored_exams_router)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as client:
        response = client.get("/api/stored-exams")

    assert response.status_code == 200
    assert len(response.json()) == len(DEFAULT_STORED_EXAMS)


def test_get_stored_exams_without_search_returns_all_sorted():
    db = _create_test_session()
    seed_stored_exams(db)
    client = _create_test_client(db)

    response = client.get("/api/stored-exams")

    assert response.status_code == 200
    payload = response.json()
    names = [item["name"] for item in payload]
    assert names == sorted(name for name, _ in DEFAULT_STORED_EXAMS)
    assert all("id" in item and "cfu" in item for item in payload)


def test_get_stored_exams_with_search_filters_case_insensitively():
    db = _create_test_session()
    seed_stored_exams(db)
    client = _create_test_client(db)

    response = client.get("/api/stored-exams", params={"search": "dati"})

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]["name"] == "Basi di Dati"
    assert payload[0]["cfu"] == 6


def test_get_stored_exams_with_non_matching_search_returns_empty_list():
    db = _create_test_session()
    seed_stored_exams(db)
    client = _create_test_client(db)

    response = client.get("/api/stored-exams", params={"search": "inesistente"})

    assert response.status_code == 200
    assert response.json() == []