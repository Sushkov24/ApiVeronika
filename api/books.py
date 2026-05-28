import uuid

from flask import request
from flask_restful import Api, Resource
from marshmallow import ValidationError

from schemas.book import BookCreateSchema
from services.book_service import BookService

books_api = Api()
_schema = BookCreateSchema()

VALID_STATUSES = {'available', 'issued'}
VALID_SORT_FIELDS = {'title', 'year'}


class BooksResource(Resource):
    def get(self):
        """
        Get paginated list of books
        ---
        tags:
          - books
        parameters:
          - name: status
            in: query
            type: string
            required: false
            enum: [available, issued]
            description: Filter by book status
          - name: author
            in: query
            type: string
            required: false
            description: Filter by author (case-insensitive exact match)
          - name: sort_by
            in: query
            type: string
            required: false
            enum: [title, year]
            description: Field to sort by
          - name: limit
            in: query
            type: integer
            required: false
            default: 10
            description: Number of items per page (1–100)
          - name: offset
            in: query
            type: integer
            required: false
            default: 0
            description: Number of items to skip
        responses:
          200:
            description: Paginated list of books
            schema:
              type: object
              properties:
                total:
                  type: integer
                limit:
                  type: integer
                offset:
                  type: integer
                items:
                  type: array
                  items:
                    $ref: '#/definitions/Book'
          422:
            description: Invalid query parameters
        """
        status = request.args.get('status')
        author = request.args.get('author')
        sort_by = request.args.get('sort_by')

        if status and status not in VALID_STATUSES:
            return {'errors': {'status': ['Must be one of: available, issued']}}, 422
        if sort_by and sort_by not in VALID_SORT_FIELDS:
            return {'errors': {'sort_by': ['Must be one of: title, year']}}, 422

        try:
            limit = int(request.args.get('limit', 10))
            offset = int(request.args.get('offset', 0))
        except (ValueError, TypeError):
            return {'errors': {'limit': ['Must be an integer']}}, 422

        if limit < 1 or limit > 100:
            return {'errors': {'limit': ['Must be between 1 and 100']}}, 422
        if offset < 0:
            return {'errors': {'offset': ['Must be >= 0']}}, 422

        service = BookService()
        total, books = service.get_all_books(
            status=status, author=author, sort_by=sort_by,
            limit=limit, offset=offset,
        )
        return {
            'total': total,
            'limit': limit,
            'offset': offset,
            'items': [b.to_dict() for b in books],
        }, 200

    def post(self):
        """
        Create a new book
        ---
        tags:
          - books
        parameters:
          - in: body
            name: body
            required: true
            schema:
              $ref: '#/definitions/BookCreate'
        responses:
          201:
            description: Book created
            schema:
              $ref: '#/definitions/Book'
          422:
            description: Validation error
        definitions:
          BookCreate:
            type: object
            required:
              - title
              - author
              - year
            properties:
              title:
                type: string
                example: The Kobzar
              author:
                type: string
                example: Taras Shevchenko
              description:
                type: string
                example: Collection of poetry
              status:
                type: string
                enum: [available, issued]
                default: available
              year:
                type: integer
                example: 1840
          Book:
            type: object
            properties:
              id:
                type: string
                format: uuid
              title:
                type: string
              author:
                type: string
              description:
                type: string
              status:
                type: string
                enum: [available, issued]
              year:
                type: integer
        """
        data = request.get_json(silent=True) or {}
        try:
            validated = _schema.load(data)
        except ValidationError as exc:
            return {'errors': exc.messages}, 422

        service = BookService()
        book = service.create_book(validated)
        return book.to_dict(), 201


class BookResource(Resource):
    def get(self, book_id):
        """
        Get a single book by UUID
        ---
        tags:
          - books
        parameters:
          - name: book_id
            in: path
            type: string
            required: true
            description: Book UUID
          - name: status
            in: query
            type: string
            required: false
            enum: [available, issued]
          - name: author
            in: query
            type: string
            required: false
        responses:
          200:
            description: Book found
            schema:
              $ref: '#/definitions/Book'
          404:
            description: Book not found
          422:
            description: Invalid UUID
        """
        try:
            book_id = str(uuid.UUID(book_id))
        except ValueError:
            return {'error': 'Invalid UUID'}, 422

        status = request.args.get('status')
        author = request.args.get('author')

        if status and status not in VALID_STATUSES:
            return {'errors': {'status': ['Must be one of: available, issued']}}, 422

        service = BookService()
        book = service.get_book_by_id(book_id, status=status, author=author)
        if book is None:
            return {'error': 'Book not found'}, 404
        return book.to_dict(), 200

    def delete(self, book_id):
        """
        Delete a book by UUID (idempotent)
        ---
        tags:
          - books
        parameters:
          - name: book_id
            in: path
            type: string
            required: true
            description: Book UUID
        responses:
          204:
            description: Deleted (or did not exist)
          422:
            description: Invalid UUID
        """
        try:
            book_id = str(uuid.UUID(book_id))
        except ValueError:
            return {'error': 'Invalid UUID'}, 422

        service = BookService()
        service.delete_book(book_id)
        return None, 204


books_api.add_resource(BooksResource, '/books/')
books_api.add_resource(BookResource, '/books/<string:book_id>')
