import uuid
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class BookStatus(str, Enum):
    available = "available"
    issued = "issued"


class BookCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    author: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=1000)
    status: BookStatus = BookStatus.available
    year: int = Field(..., ge=1000, le=2100)


class BookResponse(BaseModel):
    id: uuid.UUID
    title: str
    author: str
    description: Optional[str]
    status: BookStatus
    year: int

    model_config = {"from_attributes": True}


class PaginatedBooks(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[BookResponse]
