from repository.book_repository import BookRepository


class BookService:
    def __init__(self, repository=None):
        self.repository = repository or BookRepository()

    def get_all_books(self, status=None, author=None, sort_by=None, limit=10, offset=0):
        return self.repository.get_all(
            status=status, author=author, sort_by=sort_by, limit=limit, offset=offset
        )

    def get_book_by_id(self, book_id, status=None, author=None):
        return self.repository.get_by_id(book_id, status=status, author=author)

    def create_book(self, data):
        return self.repository.create(data)

    def delete_book(self, book_id):
        self.repository.delete(book_id)
