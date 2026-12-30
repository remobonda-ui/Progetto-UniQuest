import asyncio

from fastapi import Depends
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session

from app.config import DATABASE_URL

POOL_SIZE = 5
MAX_OVERFLOW = 10

engine = create_engine(
    DATABASE_URL,
    pool_size=POOL_SIZE,
    max_overflow=MAX_OVERFLOW,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)

# Al massimo una richiesta per connessione: le altre aspettano senza occupare thread.
db_slots = asyncio.Semaphore(POOL_SIZE + MAX_OVERFLOW)


class Base(DeclarativeBase):
    pass


# Deve restare async: se occupasse un thread, il blocco si ripresenterebbe.
async def db_slot():
    async with db_slots:
        yield


def get_db(_: None = Depends(db_slot)):
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def seed_stored_exams(db: Session) -> None:
    from app.models import DEFAULT_STORED_EXAMS, StoredExam

    count = db.scalar(select(func.count()).select_from(StoredExam)) or 0
    if count > 0:
        return

    exams = [StoredExam(name=name, cfu=cfu) for name, cfu in DEFAULT_STORED_EXAMS]
    db.add_all(exams)
    db.commit()

def search_stored_exams(db: Session, search: str | None = None) -> list["StoredExam"]:
    from app.models import StoredExam

    stmt = select(StoredExam).order_by(StoredExam.name.asc())

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(StoredExam.name.ilike(pattern))

    return list(db.scalars(stmt).all())