from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorCollection

from database.db import get_collection
from repository.book_repository import BookRepository
from schemas.book import BookCreate, BookResponse, BookStatus, PaginatedBooks, PyObjectId
from services.book_service import BookService

router = APIRouter(prefix="/books", tags=["books"])


def get_book_service(
    collection: AsyncIOMotorCollection = Depends(get_collection),
) -> BookService:
    return BookService(BookRepository(collection))


@router.get("/", response_model=PaginatedBooks, status_code=200)
async def get_all_books(
    status: Optional[BookStatus] = Query(None, description="Filter by status"),
    author: Optional[str] = Query(None, description="Filter by author (case-insensitive)"),
    sort_by: Optional[Literal["title", "year"]] = Query(None, description="Sort field"),
    limit: int = Query(10, ge=1, le=100, description="Items per page"),
    offset: int = Query(0, ge=0, description="Items to skip"),
    service: BookService = Depends(get_book_service),
) -> PaginatedBooks:
    total, books = await service.get_all_books(
        status=status, author=author, sort_by=sort_by, limit=limit, offset=offset
    )
    return PaginatedBooks(total=total, limit=limit, offset=offset, items=books)


@router.get("/{book_id}", response_model=BookResponse, status_code=200)
async def get_book(
    book_id: PyObjectId,
    status: Optional[BookStatus] = Query(None, description="Filter by status"),
    author: Optional[str] = Query(None, description="Filter by author (case-insensitive)"),
    service: BookService = Depends(get_book_service),
) -> BookResponse:
    book = await service.get_book_by_id(str(book_id), status=status, author=author)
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
    book_id: PyObjectId,
    service: BookService = Depends(get_book_service),
) -> None:
    # Idempotent: always returns 204
    await service.delete_book(str(book_id))

