#!/bin/bash

echo "Running database migrations..."
python -m alembic upgrade head || echo "WARNING: Migration failed, continuing..."

echo "Seeding database (skips if data exists)..."
python seed.py || echo "WARNING: Seed failed, continuing..."

echo "Starting server..."
exec uvicorn app.main:app --host 0.0.0.0 --port $PORT
