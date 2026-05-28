import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from database.db import get_db
from repository.book_repository import BookRepository
from schemas.book import BookCreate, BookResponse, BookStatus, CursorPage
from services.book_service import BookService

router = APIRouter(prefix="/books", tags=["books"])


def get_book_service(db: AsyncSession = Depends(get_db)) -> BookService:
    return BookService(BookRepository(db))


@router.get("/", response_model=CursorPage, status_code=200)
async def get_all_books(
    status: Optional[BookStatus] = Query(None, description="Filter by status"),
    author: Optional[str] = Query(None, description="Filter by author (case-insensitive)"),
    cursor: Optional[str] = Query(None, description="Cursor (id of last item from previous page)"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    service: BookService = Depends(get_book_service),
) -> CursorPage:
    if cursor is not None:
        try:
            uuid.UUID(cursor)
        except ValueError:
            raise HTTPException(status_code=422, detail="Invalid cursor format")

    books = await service.get_all_books(
        status=status, author=author, cursor=cursor, limit=limit + 1
    )

    if len(books) > limit:
        next_cursor: Optional[str] = str(books[limit - 1].id)
        books = books[:limit]
    else:
        next_cursor = None

    return CursorPage(items=books, next_cursor=next_cursor, limit=limit)


@router.get("/{book_id}", response_model=BookResponse, status_code=200)
async def get_book(
    book_id: uuid.UUID,
    status: Optional[BookStatus] = Query(None, description="Filter by status"),
    author: Optional[str] = Query(None, description="Filter by author (case-insensitive)"),
    service: BookService = Depends(get_book_service),
) -> BookResponse:
    book = await service.get_book_by_id(book_id, status=status, author=author)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.post("/", response_model=BookResponse, status_code=201)
async def create_book(
    book_data: BookCreate,
    service: BookService = Depends(get_book_service),
) -> BookResponse:
    return await service.create_book(book_data)


@router.delete("/{book_id}", status_code=204)
async def delete_book(
    book_id: uuid.UUID,
    service: BookService = Depends(get_book_service),
) -> None:
    # Idempotent: always returns 204, even when book does not exist
    await service.delete_book(book_id)

