from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import StoredExamResponse
from app.database import search_stored_exams

router = APIRouter(prefix="/api/stored-exams", tags=["stored-exams"])


@router.get("", response_model=list[StoredExamResponse])
def get_stored_exams(
    search: str | None = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
) -> list[StoredExamResponse]:
    return search_stored_exams(db=db, search=search)