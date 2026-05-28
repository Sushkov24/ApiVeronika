import uuid
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from api.deps import get_current_user
from database.db import get_db
from repository.book_repository import BookRepository
from schemas.book import BookCreate, BookResponse, BookStatus, PaginatedBooks
from services.book_service import BookService

router = APIRouter(
    prefix='/books',
    tags=['books'],
    dependencies=[Depends(get_current_user)],
)


def get_book_service(db: Session = Depends(get_db)) -> BookService:
    return BookService(BookRepository(db))


@router.get('/', response_model=PaginatedBooks, status_code=200)
def get_all_books(
    status: Optional[BookStatus] = Query(None),
    author: Optional[str] = Query(None),
    sort_by: Optional[Literal['title', 'year']] = Query(None),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    service: BookService = Depends(get_book_service),
) -> PaginatedBooks:
    total, books = service.get_all_books(
        status=status, author=author, sort_by=sort_by, limit=limit, offset=offset,
    )
    return PaginatedBooks(total=total, limit=limit, offset=offset, items=books)


@router.get('/{book_id}', response_model=BookResponse, status_code=200)
def get_book(
    book_id: str,
    status: Optional[BookStatus] = Query(None),
    author: Optional[str] = Query(None),
    service: BookService = Depends(get_book_service),
) -> BookResponse:
    try:
        book_id = str(uuid.UUID(book_id))
    except ValueError:
        raise HTTPException(status_code=422, detail='Invalid UUID')
    book = service.get_book_by_id(book_id, status=status, author=author)
    if book is None:
        raise HTTPException(status_code=404, detail='Book not found')
    return book


@router.post('/', response_model=BookResponse, status_code=201)
def create_book(
    data: BookCreate,
    service: BookService = Depends(get_book_service),
) -> BookResponse:
    return service.create_book(data)


@router.delete('/{book_id}', status_code=204)
def delete_book(
    book_id: str,
    service: BookService = Depends(get_book_service),
) -> None:
    try:
        book_id = str(uuid.UUID(book_id))
    except ValueError:
        raise HTTPException(status_code=422, detail='Invalid UUID')
    service.delete_book(book_id)
