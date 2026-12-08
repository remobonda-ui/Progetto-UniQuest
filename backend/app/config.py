import os

DEVELOPMENT = os.getenv("DEV", "false").lower() == "true"

DATABASE_NAME = os.getenv("POSTGRES_DB", "")
DATABASE_USER = os.getenv("POSTGRES_USER", "")
DATABASE_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")
DATABASE_URL = f"postgresql+psycopg://{DATABASE_USER}:{DATABASE_PASSWORD}@db:5432/{DATABASE_NAME}"

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_DAYS = 30
COOKIE_SECURE = False if DEVELOPMENT else True


SECRET_KEY = os.getenv("SECRET_KEY", "")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

ORE_PER_CFU = 60

BADGES = {
    "test_badge": {
        "name": "Test Badge",
        "description": "Test badge...",
    }
}