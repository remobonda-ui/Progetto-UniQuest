import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./uniquest.db")
SECRET_KEY = os.getenv("SECRET_KEY", "cambia-questa-chiave")
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",")
