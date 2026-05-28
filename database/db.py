import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv(
    'DATABASE_URL', 'postgresql://lib_user:password@localhost:5432/library'
)

# Lazy — initialized by init_db() or on first get_db() call.
# This avoids importing psycopg2 at module load time (important for tests).
engine = None
SessionLocal = None


class Base(DeclarativeBase):
    pass


def init_db(url: str = DATABASE_URL) -> None:
    global engine, SessionLocal
    engine = create_engine(url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    if SessionLocal is None:
        init_db()
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
