# File: backend/alembic/versions/001_initial.py
"""Initial schema — all 7 entities

Revision ID: 001
Revises:
Create Date: 2025-01-01 00:00:00.000000
"""
from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Enum types
species_enum = postgresql.ENUM("dog", "cat", "other", name="species_enum", create_type=False)
size_enum = postgresql.ENUM("xs", "s", "m", "l", "xl", name="size_enum", create_type=False)
match_status_enum = postgresql.ENUM("pending", "matched", name="match_status_enum", create_type=False)
swipe_decision_enum = postgresql.ENUM("like", "pass", name="swipe_decision_enum", create_type=False)


def upgrade() -> None:
    # Create enum types
    op.execute("CREATE TYPE species_enum AS ENUM ('dog', 'cat', 'other')")
    op.execute("CREATE TYPE size_enum AS ENUM ('xs', 's', 'm', 'l', 'xl')")
    op.execute("CREATE TYPE match_status_enum AS ENUM ('pending', 'matched')")
    op.execute("CREATE TYPE swipe_decision_enum AS ENUM ('like', 'pass')")

    # 1) users
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(320), unique=True, nullable=False, index=True),
        sa.Column("password_hash", sa.String(128), nullable=False),
        sa.Column("is_verified", sa.Boolean(), server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # 2) pets
    op.create_table(
        "pets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("species", species_enum, nullable=False),
        sa.Column("breed", sa.String(100), nullable=True),
        sa.Column("age_months", sa.Integer(), nullable=False),
        sa.Column("size_class", size_enum, nullable=False),
        sa.Column("energy_level", sa.Integer(), nullable=False),
        sa.Column("temperament_tags", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("vaccination_verified", sa.Boolean(), server_default="false"),
        sa.Column("aggression_flag", sa.Boolean(), server_default="false"),
        sa.Column("latitude", sa.Float(), nullable=False),
        sa.Column("longitude", sa.Float(), nullable=False),
        sa.Column("photos", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # 3) blocks
    op.create_table(
        "blocks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("blocker_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("blocked_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.UniqueConstraint("blocker_user_id", "blocked_user_id", name="uq_block"),
    )

    # 4) reports
    op.create_table(
        "reports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("reporter_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reported_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reason", sa.String(255), nullable=False),
        sa.Column("details", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # 5) matches
    op.create_table(
        "matches",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("pet_a_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("pets.id"), nullable=False),
        sa.Column("pet_b_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("pets.id"), nullable=False),
        sa.Column("user_a_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("user_b_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", match_status_enum, server_default="matched"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # 6) swipes
    op.create_table(
        "swipes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("from_pet_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("pets.id"), nullable=False),
        sa.Column("to_pet_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("pets.id"), nullable=False),
        sa.Column("decision", swipe_decision_enum, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("from_pet_id", "to_pet_id", name="uq_swipe"),
    )

    # 7) messages
    op.create_table(
        "messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("match_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("matches.id"), nullable=False),
        sa.Column("sender_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("messages")
    op.drop_table("swipes")
    op.drop_table("matches")
    op.drop_table("reports")
    op.drop_table("blocks")
    op.drop_table("pets")
    op.drop_table("users")
    op.execute("DROP TYPE IF EXISTS swipe_decision_enum")
    op.execute("DROP TYPE IF EXISTS match_status_enum")
    op.execute("DROP TYPE IF EXISTS size_enum")
    op.execute("DROP TYPE IF EXISTS species_enum")
