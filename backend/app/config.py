import os

def _get_int_env(name: str , default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    try:
        return int(value)
    except ValueError:
        raise ValueError(f"Environment variable {name} must be an integer.")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./uniquest.db")
SECRET_KEY = os.getenv("SECRET_KEY", "cambia-questa-chiave")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")

#Coefficienti di gioco
HP_PER_CFU = _get_int_env("HP_PER_CFU", 10)
MINUTES_PER_HP = _get_int_env("MINUTES_PER_HP", 60)
MIN_MINUTES_PER_HP = _get_int_env("MIN_MINUTES_PER_HP", 10)
DEFAULT_STUDY_MINUTES = _get_int_env("DEFAULT_STUDY_MINUTES", 25)
DEFAULT_BREAK_MINUTES = _get_int_env("DEFAULT_BREAK_MINUTES", 5)
STREAK_SHORT_BADGE_DAYS = _get_int_env("STREAK_SHORT_BADGE_DAYS", 7)
STREAK_LONG_BADGE_DAYS = _get_int_env("STREAK_LONG_BADGE_DAYS", 30)
TEN_HOURS_BADGE_MINUTES = _get_int_env("TEN_HOURS_BADGE_MINUTES", 600)
MAX_MINUTES_PER_HP = _get_int_env("MAX_MINUTES_PER_HP", 60)