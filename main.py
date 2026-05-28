from fastapi import FastAPI

from api.books import router as books_router

app = FastAPI(
    title="Library API",
    description="REST API for managing a library book collection",
    version="1.0.0",
)

app.include_router(books_router)


@app.get("/", tags=["health"])
async def root() -> dict:
    return {"message": "Library API is running"}
