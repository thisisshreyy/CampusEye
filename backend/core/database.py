import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./campuseye.db"


def _int_env(name: str, default: int, minimum: int, maximum: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise RuntimeError(f"{name} must be between {minimum} and {maximum}")
    return value


def _create_app_engine():
    global DATABASE_URL
    engine_kwargs = {"echo": False, "pool_pre_ping": True}
    if not DATABASE_URL.startswith("sqlite"):
        engine_kwargs["pool_size"] = _int_env("DB_POOL_SIZE", 5, 1, 50)
        engine_kwargs["max_overflow"] = _int_env("DB_MAX_OVERFLOW", 10, 0, 100)
    else:
        engine_kwargs["connect_args"] = {"check_same_thread": False}

    try:
        eng = create_engine(DATABASE_URL, **engine_kwargs)
        # Test connection
        with eng.connect():
            pass
        return eng
    except Exception:
        # Fall back to SQLite if PostgreSQL fails in local development
        if not DATABASE_URL.startswith("sqlite") and os.getenv("APP_ENV", "development").strip().lower() != "production":
            DATABASE_URL = "sqlite:///./campuseye.db"
            return create_engine(DATABASE_URL, echo=False, pool_pre_ping=True, connect_args={"check_same_thread": False})
        raise


engine = _create_app_engine()

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()

    try:
        yield db
    finally:
        db.close()
