FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["sh", "-c", "python -c 'from main import create_app; from database.db import db; app=create_app(); ctx=app.app_context(); ctx.push(); db.create_all()' && gunicorn --bind 0.0.0.0:8000 wsgi:app"]
