import uuid
from typing import Any, Dict, List, Optional

from models.books_data import books_db


class BookRepository:
    async def get_all(self) -> List[Dict[str, Any]]:
        return books_db.copy()

    async def get_by_id(self, book_id: uuid.UUID) -> Optional[Dict[str, Any]]:
        for book in books_db:
            if book["id"] == book_id:
                return book.copy()
        return None

    async def create(self, book_data: Dict[str, Any]) -> Dict[str, Any]:
        books_db.append(book_data)
        return book_data.copy()

    async def delete(self, book_id: uuid.UUID) -> bool:
        for i, book in enumerate(books_db):
            if book["id"] == book_id:
                books_db.pop(i)
                return True
        return False
