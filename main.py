import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from api.books import router as books_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    if os.getenv("TESTING") != "1":
        from database.db import engine, init_db

        await init_db()
        yield
        await engine.dispose()
    else:
        yield


app = FastAPI(
    title="Library API",
    description="REST API for managing a library book collection",
    version="2.0.0",
    lifespan=lifespan,
)

app.include_router(books_router)


@app.get("/", tags=["health"])
async def root() -> dict:
    return {"message": "Library API is running"}
