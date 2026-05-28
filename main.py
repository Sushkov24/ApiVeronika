import os

from flask import Flask
from flasgger import Swagger

from database.db import db, init_db


def create_app(config=None):
    app = Flask(__name__)

    app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv(
        'DATABASE_URL', 'postgresql://lib_user:password@localhost:5432/library'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    if config:
        app.config.update(config)

    init_db(app)

    from api.books import books_api
    books_api.init_app(app)

    Swagger(app, template={
        'swagger': '2.0',
        'info': {
            'title': 'Library API',
            'description': 'Library management REST API built with Flask-restful',
            'version': '5.0.0',
        },
        'consumes': ['application/json'],
        'produces': ['application/json'],
    })

    return app


if __name__ == '__main__':
    application = create_app()
    with application.app_context():
        db.create_all()
    application.run(debug=True, host='0.0.0.0', port=8000)
