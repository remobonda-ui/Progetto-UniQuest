from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from app import models
from app.database import Base, engine , SessionLocal, seed_stored_exams
from app.config import CORS_ORIGINS
from app.routers import sessions
from app.routers import auth , exams , profile , stored_exams, 
from contextlib import asynccontextmanager


MESSAGES = {
    "missing": "Campo obbligatorio",
    "string_too_short": "Deve contenere almeno {min_length} caratteri",
    "string_too_long": "Deve contenere al massimo {max_length} caratteri",
    "greater_than_equal": "Deve essere almeno {ge}",
    "less_than_equal": "Deve essere al massimo {le}",
    "int_parsing": "Deve essere un numero intero",
    "bool_parsing": "Valore non valido"
}


@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="UniQuest API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(exams.router)
app.include_router(profile.router)
app.include_router(stored_exams.router)
app.include_router(sessions.router)

@app.get("/api/health")
def health():
    return {"status": "ok"}

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    errors = {}
    for err in exc.errors():
        field = ".".join(str(p) for p in err["loc"] if p != "body") or "body"

        if err["type"] in MESSAGES:
            msg = MESSAGES[err["type"]].format(**err.get("ctx", {}))
        else:
            msg = err["msg"].removeprefix("Value error, ")

        errors.setdefault(field, msg)

    return JSONResponse(
        status_code=422,
        content={"detail": "Dati non validi", "errors": errors},
    )




@asynccontextmanager
async def lifespan(app: FastAPI):
    with SessionLocal() as db:
        seed_stored_exams(db)
    yield


app = FastAPI(title="UniQuest", lifespan=lifespan)

