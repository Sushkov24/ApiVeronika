import uuid
from typing import Any, Dict, List, Optional

from repository.book_repository import BookRepository
from schemas.book import BookCreate, BookStatus


class BookService:
    def __init__(self, repository: BookRepository) -> None:
        self.repository = repository

    async def get_all_books(
        self,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
        sort_by: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        books = await self.repository.get_all()

        if status is not None:
            books = [b for b in books if b["status"] == status.value]

        if author is not None:
            books = [b for b in books if b["author"].lower() == author.lower()]

        if sort_by == "title":
            books.sort(key=lambda b: b["title"].lower())
        elif sort_by == "year":
            books.sort(key=lambda b: b["year"])

        return books

    async def get_book_by_id(
        self,
        book_id: uuid.UUID,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        book = await self.repository.get_by_id(book_id)
        if book is None:
            return None
        if status is not None and book["status"] != status.value:
            return None
        if author is not None and book["author"].lower() != author.lower():
            return None
        return book

    async def create_book(self, book_data: BookCreate) -> Dict[str, Any]:
        book: Dict[str, Any] = {
            "id": uuid.uuid4(),
            "title": book_data.title,
            "author": book_data.author,
            "description": book_data.description,
            "status": book_data.status.value,
            "year": book_data.year,
        }
        return await self.repository.create(book)

    async def delete_book(self, book_id: uuid.UUID) -> None:
        # Idempotent — no error if book does not exist
        await self.repository.delete(book_id)
