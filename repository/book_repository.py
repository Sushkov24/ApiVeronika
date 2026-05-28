import uuid
from typing import List, Optional

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models.book import BookModel
from schemas.book import BookCreate, BookStatus


class BookRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_all(
        self,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
        cursor: Optional[str] = None,
        limit: int = 10,
    ) -> List[BookModel]:
        query = select(BookModel)

        if status is not None:
            query = query.where(BookModel.status == status.value)

        if author is not None:
            query = query.where(func.lower(BookModel.author) == author.lower())

        if cursor is not None:
            cursor_uuid = uuid.UUID(cursor)
            query = query.where(BookModel.id > cursor_uuid)

        result = await self.session.execute(query.order_by(BookModel.id).limit(limit))
        return list(result.scalars().all())

    async def get_by_id(
        self,
        book_id: uuid.UUID,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
    ) -> Optional[BookModel]:
        query = select(BookModel).where(BookModel.id == book_id)

        if status is not None:
            query = query.where(BookModel.status == status.value)

        if author is not None:
            query = query.where(func.lower(BookModel.author) == author.lower())

        result = await self.session.execute(query)
        return result.scalar_one_or_none()

    async def create(self, book_data: BookCreate) -> BookModel:
        book = BookModel(
            id=uuid.uuid4(),
            title=book_data.title,
            author=book_data.author,
            description=book_data.description,
            status=book_data.status.value,
            year=book_data.year,
        )
        self.session.add(book)
        await self.session.commit()
        await self.session.refresh(book)
        return book

    async def delete(self, book_id: uuid.UUID) -> None:
        stmt = delete(BookModel).where(BookModel.id == book_id)
        await self.session.execute(stmt)
        await self.session.commit()
