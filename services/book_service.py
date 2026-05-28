from repository.book_repository import BookRepository
from schemas.book import BookCreate


class BookService:
    def __init__(self, repo: BookRepository) -> None:
        self.repo = repo

    def get_all_books(self, status=None, author=None, sort_by=None, limit=10, offset=0):
        return self.repo.get_all(
            status=status, author=author, sort_by=sort_by, limit=limit, offset=offset
        )

    def get_book_by_id(self, book_id: str, status=None, author=None):
        return self.repo.get_by_id(book_id, status=status, author=author)

    def create_book(self, data: BookCreate):
        return self.repo.create(data.model_dump())

    def delete_book(self, book_id: str) -> None:
        self.repo.delete(book_id)
