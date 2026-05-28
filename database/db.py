import os

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorCollection

MONGO_URL: str = os.getenv("MONGO_URL", "mongodb://mongo_admin:password@localhost:27017")
MONGO_DB_NAME: str = os.getenv("MONGO_DB", "books")

client: AsyncIOMotorClient = AsyncIOMotorClient(MONGO_URL)
database = client[MONGO_DB_NAME]


async def get_collection() -> AsyncIOMotorCollection:
    return database["books"]
