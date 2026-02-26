# File: backend/alembic/env.py
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from app.db import Base
from app.models import User, Pet, Block, Report, Match, Swipe, Message  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

# Use sync URL for Alembic (it doesn't support asyncpg)
_raw = os.getenv("DATABASE_URL", config.get_main_option("sqlalchemy.url"))
# Render gives postgres:// — fix to postgresql://
sync_url = _raw.replace("postgres://", "postgresql://", 1) if _raw.startswith("postgres://") else _raw
sync_url = sync_url.replace("postgresql+asyncpg://", "postgresql://") if sync_url else sync_url


def run_migrations_offline() -> None:
    context.configure(
        url=sync_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(sync_url, poolclass=pool.NullPool)
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
