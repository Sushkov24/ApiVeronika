import uuid
from typing import List, Literal, Optional

from fastapi import APIRouter, HTTPException, Query

from repository.book_repository import BookRepository
from schemas.book import BookCreate, BookResponse, BookStatus
from services.book_service import BookService

router = APIRouter(prefix="/books", tags=["books"])


def get_book_service() -> BookService:
    return BookService(BookRepository())


@router.get("/", response_model=List[BookResponse], status_code=200)
async def get_all_books(
    status: Optional[BookStatus] = Query(None, description="Filter by status"),
    author: Optional[str] = Query(None, description="Filter by author (case-insensitive)"),
    sort_by: Optional[Literal["title", "year"]] = Query(None, description="Sort field"),
) -> List[BookResponse]:
    service = get_book_service()
    books = await service.get_all_books(status=status, author=author, sort_by=sort_by)
    return books


@router.get("/{book_id}", response_model=BookResponse, status_code=200)
async def get_book(
    book_id: uuid.UUID,
    status: Optional[BookStatus] = Query(None, description="Filter by status"),
    author: Optional[str] = Query(None, description="Filter by author (case-insensitive)"),
) -> BookResponse:
    service = get_book_service()
    book = await service.get_book_by_id(book_id, status=status, author=author)
    if book is None:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


@router.post("/", response_model=BookResponse, status_code=201)
async def create_book(book_data: BookCreate) -> BookResponse:
    service = get_book_service()
    book = await service.create_book(book_data)
    return book


@router.delete("/{book_id}", status_code=204)
async def delete_book(book_id: uuid.UUID) -> None:
    # Idempotent: always returns 204, even when book does not exist
    service = get_book_service()
    await service.delete_book(book_id)
