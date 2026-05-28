import uuid

from sqlalchemy.orm import Session

from models.book import Book


class BookRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_all(self, status=None, author=None, sort_by=None, limit=10, offset=0):
        q = self.db.query(Book)
        if status:
            q = q.filter(Book.status == status)
        if author:
            q = q.filter(Book.author.ilike(author))
        total = q.count()
        if sort_by == 'title':
            q = q.order_by(Book.title)
        elif sort_by == 'year':
            q = q.order_by(Book.year)
        return total, q.offset(offset).limit(limit).all()

    def get_by_id(self, book_id: str, status=None, author=None):
        q = self.db.query(Book).filter(Book.id == book_id)
        if status:
            q = q.filter(Book.status == status)
        if author:
            q = q.filter(Book.author.ilike(author))
        return q.first()

    def create(self, data: dict) -> Book:
        book = Book(id=str(uuid.uuid4()), **data)
        self.db.add(book)
        self.db.commit()
        self.db.refresh(book)
        return book

    def delete(self, book_id: str) -> None:
        book = self.db.query(Book).filter(Book.id == book_id).first()
        if book:
            self.db.delete(book)
            self.db.commit()
