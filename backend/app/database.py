from requests import Session
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import DATABASE_URL
from backend.app.models import DEFAULT_STORED_EXAMS, StoredExam

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_stored_exams(db: Session) -> None:
    count = db.scalar(select(func.count()).select_from(StoredExam)) or 0
    if count > 0:
        return

    exams = [StoredExam(name=name, cfu=cfu) for name, cfu in DEFAULT_STORED_EXAMS]
    db.add_all(exams)
    db.commit()

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import StoredExam


def search_stored_exams(db: Session, search: str | None = None) -> list[StoredExam]:
    stmt = select(StoredExam).order_by(StoredExam.name.asc())

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(StoredExam.name.ilike(pattern))

    return list(db.scalars(stmt).all())