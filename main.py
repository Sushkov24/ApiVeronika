from fastapi import FastAPI

from api.auth import router as auth_router
from api.books import router as books_router
from api.health import router as health_router


def create_app() -> FastAPI:
    app = FastAPI(
        title='Library API',
        description='REST API for managing a library book collection with JWT auth and rate limiting',
        version='7.0.0',
    )
    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(books_router)
    return app


app = create_app()
