# Production entry point: uvicorn wsgi:app --host 0.0.0.0 --port 8000
# Initialises the DB engine and creates all tables before serving requests.
from database.db import Base, init_db
from models.book import Book  # noqa: F401
from models.user import User  # noqa: F401

init_db()

from database.db import engine  # noqa: E402

Base.metadata.create_all(engine)

from main import app  # noqa: F401, E402
