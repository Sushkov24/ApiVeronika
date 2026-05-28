from typing import List, Optional, Tuple

from repository.book_repository import BookRepository
from schemas.book import BookCreate, BookResponse, BookStatus


class BookService:
    def __init__(self, repository: BookRepository) -> None:
        self.repository = repository

    async def get_all_books(
        self,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
        sort_by: Optional[str] = None,
        limit: int = 10,
        offset: int = 0,
    ) -> Tuple[int, List[BookResponse]]:
        return await self.repository.get_all(
            status=status,
            author=author,
            sort_by=sort_by,
            limit=limit,
            offset=offset,
        )

    async def get_book_by_id(
        self,
        book_id: str,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
    ) -> Optional[BookResponse]:
        return await self.repository.get_by_id(book_id, status=status, author=author)

    async def create_book(self, book_data: BookCreate) -> BookResponse:
        return await self.repository.create(book_data)

    async def delete_book(self, book_id: str) -> None:
        await self.repository.delete(book_id)

