import uuid
from typing import List, Optional

from models.book import BookModel
from repository.book_repository import BookRepository
from schemas.book import BookCreate, BookStatus


class BookService:
    def __init__(self, repository: BookRepository) -> None:
        self.repository = repository

    async def get_all_books(
        self,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: int = 10,
    ) -> List[BookModel]:
        return await self.repository.get_all(
            status=status,
            author=author,
            cursor=cursor,
            limit=limit,
        )

    async def get_book_by_id(
        self,
        book_id: uuid.UUID,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
    ) -> Optional[BookModel]:
        return await self.repository.get_by_id(book_id, status=status, author=author)

    async def create_book(self, book_data: BookCreate) -> BookModel:
        return await self.repository.create(book_data)

    async def delete_book(self, book_id: uuid.UUID) -> None:
        # Idempotent — no error if book does not exist
        await self.repository.delete(book_id)
