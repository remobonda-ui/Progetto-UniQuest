import os

def _get_int_env(name: str , default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"Environment variable {name} must be an integer.")
DEVELOPMENT = os.getenv("DEV", "false").lower() == "true"

DATABASE_NAME = os.getenv("POSTGRES_DB", "")
DATABASE_USER = os.getenv("POSTGRES_USER", "")
DATABASE_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    f"postgresql+psycopg://{DATABASE_USER}:{DATABASE_PASSWORD}@db:5432/{DATABASE_NAME}",
)

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_DAYS = 30
COOKIE_SECURE = False if DEVELOPMENT else True


SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY:
    raise ValueError("Environment variable SECRET_KEY must be set.")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

#Coefficienti di gioco
HP_PER_CFU = _get_int_env("HP_PER_CFU", 10)
MIN_MINUTES_PER_HP = _get_int_env("MIN_MINUTES_PER_HP", 10)
MAX_MINUTES_PER_HP = _get_int_env("MAX_MINUTES_PER_HP", 60)
MINUTES_PER_HP = _get_int_env("MINUTES_PER_HP", 60)
DEFAULT_STUDY_MINUTES = _get_int_env("DEFAULT_STUDY_MINUTES", 25)
DEFAULT_BREAK_MINUTES = _get_int_env("DEFAULT_BREAK_MINUTES", 5)
STREAK_SHORT_BADGE_DAYS = _get_int_env("STREAK_SHORT_BADGE_DAYS", 7)
STREAK_LONG_BADGE_DAYS = _get_int_env("STREAK_LONG_BADGE_DAYS", 30)
TEN_HOURS_BADGE_MINUTES = _get_int_env("TEN_HOURS_BADGE_MINUTES", 600)

MIN_STUDY_MINUTES = _get_int_env("MIN_STUDY_MINUTES", 15)
MAX_STUDY_MINUTES = _get_int_env("MAX_STUDY_MINUTES", 60)
MIN_BREAK_MINUTES = _get_int_env("MIN_BREAK_MINUTES", 5)
MAX_BREAK_MINUTES = _get_int_env("MAX_BREAK_MINUTES", 30)
SESSION_MINUTES_TOLERANCE = _get_int_env("SESSION_MINUTES_TOLERANCE", 2)

BADGES = {
    "Primo_sangue": {
        "name": "Primo sangue",
        "description": "Hai sconfitto il tuo primo esame. Aura.",
    },
    "streak_corta": {
        "name": "Secchioncino",
        "description": "Hai raggiunto una streak di 7 giorni. Sei un grande.",
    },
    "streak_lunga": {
        "name": "Secchione",
        "description": "Streak di 30?! Wow, sei un mostro.",
    },
    "dieci_ore": {
        "name": "Studio matto e disperato",
        "description": "Hai studiato in totale per 10 ore. Crazy.",
    },
}

