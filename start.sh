#!/bin/bash
set -e

echo "Running database migrations..."
python -m alembic upgrade head

echo "Seeding database (skips if data exists)..."
python seed.py

echo "Starting server..."
exec uvicorn app.main:app --host 0.0.0.0 --port $PORT
