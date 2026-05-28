from database.db import db
from models.book import Book


class BookRepository:
    def get_all(self, status=None, author=None, sort_by=None, limit=10, offset=0):
        query = db.session.query(Book)
        if status:
            query = query.filter(Book.status == status)
        if author:
            query = query.filter(Book.author.ilike(author))
        total = query.count()
        if sort_by == 'title':
            query = query.order_by(Book.title)
        elif sort_by == 'year':
            query = query.order_by(Book.year)
        items = query.offset(offset).limit(limit).all()
        return total, items

    def get_by_id(self, book_id, status=None, author=None):
        query = db.session.query(Book).filter(Book.id == book_id)
        if status:
            query = query.filter(Book.status == status)
        if author:
            query = query.filter(Book.author.ilike(author))
        return query.first()

    def create(self, data):
        book = Book(**data)
        db.session.add(book)
        db.session.commit()
        db.session.refresh(book)
        return book

    def delete(self, book_id):
        book = db.session.query(Book).filter(Book.id == book_id).first()
        if book:
            db.session.delete(book)
            db.session.commit()
