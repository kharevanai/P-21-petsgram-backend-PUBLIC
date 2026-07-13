#!/bin/bash
# Wipes the DB, reseeds fresh demo data, then starts the server.
# Use this while testing so every run starts clean.
set -e
cd "$(dirname "$0")"
RESET_DB=1 python3 seed.py
exec uvicorn app.main:app --reload
