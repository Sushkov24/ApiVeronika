import uuid
from typing import List, Optional, Tuple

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
        sort_by: Optional[str] = None,
        limit: int = 10,
        offset: int = 0,
    ) -> Tuple[int, List[BookModel]]:
        query = select(BookModel)
        count_query = select(func.count()).select_from(BookModel)

        if status is not None:
            query = query.where(BookModel.status == status.value)
            count_query = count_query.where(BookModel.status == status.value)

        if author is not None:
            query = query.where(func.lower(BookModel.author) == author.lower())
            count_query = count_query.where(
                func.lower(BookModel.author) == author.lower()
            )

        if sort_by == "title":
            query = query.order_by(BookModel.title)
        elif sort_by == "year":
            query = query.order_by(BookModel.year)

        total_result = await self.session.execute(count_query)
        total: int = total_result.scalar_one()

        result = await self.session.execute(query.limit(limit).offset(offset))
        books = list(result.scalars().all())

        return total, books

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
