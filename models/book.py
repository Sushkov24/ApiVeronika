import uuid

from sqlalchemy import Column, Integer, String, Text

from database.db import Base


class Book(Base):
    __tablename__ = 'books'

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(255), nullable=False)
    author = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(20), nullable=False, default='available')
    year = Column(Integer, nullable=False)
