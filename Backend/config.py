"""Central configuration. Secrets come from environment variables (see .env.example)."""
import os
import secrets
import warnings

from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./truthlens_dev.db")
# Replit/Heroku-style URLs start with postgres:// which SQLAlchemy 2 no longer accepts.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
# Pin the psycopg2 driver (SQLAlchemy's default for plain postgresql:// changed to psycopg3).
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)

JWT_SECRET = os.getenv("JWT_SECRET", "")
if not JWT_SECRET:
    warnings.warn("JWT_SECRET is not set - using a random key; logins will not survive a restart. "
                  "Set JWT_SECRET in your environment for deployment.")
    JWT_SECRET = secrets.token_urlsafe(48)
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))

CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",") if o.strip()]

MAX_ARTICLE_CHARS = 50_000
