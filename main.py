from fastapi import FastAPI

from api.auth import router as auth_router
from api.books import router as books_router


def create_app() -> FastAPI:
    app = FastAPI(
        title='Library API',
        description='REST API for managing a library book collection with JWT authentication',
        version='6.0.0',
    )
    app.include_router(auth_router)
    app.include_router(books_router)
    return app


app = create_app()
