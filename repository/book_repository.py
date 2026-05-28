import re
from typing import List, Optional, Tuple

from bson import ObjectId
from motor.motor_asyncio import AsyncIOMotorCollection

from schemas.book import BookCreate, BookResponse, BookStatus


class BookRepository:
    def __init__(self, collection: AsyncIOMotorCollection) -> None:
        self.collection = collection

    async def get_all(
        self,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
        sort_by: Optional[str] = None,
        limit: int = 10,
        offset: int = 0,
    ) -> Tuple[int, List[BookResponse]]:
        query: dict = {}

        if status is not None:
            query["status"] = status.value

        if author is not None:
            query["author"] = {"$regex": f"^{re.escape(author)}$", "$options": "i"}

        total: int = await self.collection.count_documents(query)

        cursor = self.collection.find(query)  # sync — returns cursor
        if sort_by == "title":
            cursor = cursor.sort("title", 1)
        elif sort_by == "year":
            cursor = cursor.sort("year", 1)
        cursor = cursor.skip(offset).limit(limit)
        docs = await cursor.to_list(length=limit)

        return total, [BookResponse.model_validate(doc) for doc in docs]

    async def get_by_id(
        self,
        book_id: str,
        status: Optional[BookStatus] = None,
        author: Optional[str] = None,
    ) -> Optional[BookResponse]:
        query: dict = {"_id": ObjectId(book_id)}

        if status is not None:
            query["status"] = status.value

        if author is not None:
            query["author"] = {"$regex": f"^{re.escape(author)}$", "$options": "i"}

        doc = await self.collection.find_one(query)
        if doc is None:
            return None
        return BookResponse.model_validate(doc)

    async def create(self, book_data: BookCreate) -> BookResponse:
        doc = book_data.model_dump(mode="json")
        result = await self.collection.insert_one(doc)
        doc["_id"] = result.inserted_id
        return BookResponse.model_validate(doc)

    async def delete(self, book_id: str) -> None:
        response = await self.collection.delete_one({"_id": ObjectId(book_id)})
        _ = response.deleted_count  # idempotent — no error if not found

