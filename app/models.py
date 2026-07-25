# File: backend/app/models.py
import uuid
import json as _json
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    TypeDecorator,
    UniqueConstraint,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, is_sqlite


# ---------------------------------------------------------------------------
# Cross-DB compatible types (PostgreSQL + SQLite)
# ---------------------------------------------------------------------------
class UUIDType(TypeDecorator):
    """UUID stored as CHAR(36) on SQLite, native UUID on PostgreSQL."""
    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        # Alembic creates these columns as native UUID on PostgreSQL.
        # as_uuid=False so every driver hands us a string to parse below.
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.UUID(as_uuid=False))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is not None:
            return str(value)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            if isinstance(value, uuid.UUID):
                return value
            return uuid.UUID(value)
        return value


class StringList(TypeDecorator):
    """List[str] stored as JSON text on SQLite, native ARRAY on PostgreSQL."""
    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        # Alembic creates these columns as ARRAY(String) on PostgreSQL, so the
        # list must pass through untouched there. JSON text is SQLite only.
        if dialect.name == "postgresql":
            return dialect.type_descriptor(postgresql.ARRAY(String()))
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        if value is not None:
            if dialect.name == "postgresql":
                return value
            return _json.dumps(value)
        return value

    def process_result_value(self, value, dialect):
        if value is not None:
            if isinstance(value, list):
                return value
            return _json.loads(value)
        return value


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> uuid.UUID:
    return uuid.uuid4()


# ---------------------------------------------------------------------------
# 1) User
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUIDType(), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    avatar_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    pets = relationship("Pet", back_populates="owner", lazy="selectin")


# ---------------------------------------------------------------------------
# 2) Pet
# ---------------------------------------------------------------------------
class Pet(Base):
    __tablename__ = "pets"

    id: Mapped[uuid.UUID] = mapped_column(UUIDType(), primary_key=True, default=_uuid)
    owner_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("users.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Enum names must match alembic 001, on Postgres these are native enum
    # columns and a plain VARCHAR bind param cannot be compared to them.
    species: Mapped[str] = mapped_column(
        Enum("dog", "cat", "other", name="species_enum",
             native_enum=True, create_constraint=False),
        nullable=False)
    breed: Mapped[str | None] = mapped_column(String(100), nullable=True)
    age_months: Mapped[int] = mapped_column(Integer, nullable=False)
    size_class: Mapped[str] = mapped_column(
        Enum("xs", "s", "m", "l", "xl", name="size_enum",
             native_enum=True, create_constraint=False),
        nullable=False)
    energy_level: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-5
    temperament_tags: Mapped[list[str] | None] = mapped_column(StringList(), nullable=True, default=list)
    vaccination_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    aggression_flag: Mapped[bool] = mapped_column(Boolean, default=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    photos: Mapped[list[str] | None] = mapped_column(StringList(), nullable=True, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    owner = relationship("User", back_populates="pets", lazy="joined")


# ---------------------------------------------------------------------------
# 3) Block
# ---------------------------------------------------------------------------
class Block(Base):
    __tablename__ = "blocks"
    __table_args__ = (
        UniqueConstraint("blocker_user_id", "blocked_user_id", name="uq_block"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType(), primary_key=True, default=_uuid)
    blocker_user_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("users.id"), nullable=False)
    blocked_user_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("users.id"), nullable=False)


# ---------------------------------------------------------------------------
# 4) Report
# ---------------------------------------------------------------------------
class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(UUIDType(), primary_key=True, default=_uuid)
    reporter_user_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("users.id"), nullable=False)
    reported_user_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("users.id"), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


# ---------------------------------------------------------------------------
# 5) Match
# ---------------------------------------------------------------------------
class Match(Base):
    __tablename__ = "matches"

    id: Mapped[uuid.UUID] = mapped_column(UUIDType(), primary_key=True, default=_uuid)
    pet_a_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("pets.id"), nullable=False)
    pet_b_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("pets.id"), nullable=False)
    user_a_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("users.id"), nullable=False)
    user_b_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("users.id"), nullable=False)
    status: Mapped[str] = mapped_column(
        Enum("pending", "matched", name="match_status_enum",
             native_enum=True, create_constraint=False),
        default="matched")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    pet_a = relationship("Pet", foreign_keys=[pet_a_id], lazy="joined")
    pet_b = relationship("Pet", foreign_keys=[pet_b_id], lazy="joined")


# ---------------------------------------------------------------------------
# 6) Swipe
# ---------------------------------------------------------------------------
class Swipe(Base):
    __tablename__ = "swipes"
    __table_args__ = (
        UniqueConstraint("from_pet_id", "to_pet_id", name="uq_swipe"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUIDType(), primary_key=True, default=_uuid)
    from_pet_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("pets.id"), nullable=False)
    to_pet_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("pets.id"), nullable=False)
    decision: Mapped[str] = mapped_column(
        Enum("like", "pass", name="swipe_decision_enum",
             native_enum=True, create_constraint=False),
        nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)

    from_pet = relationship("Pet", foreign_keys=[from_pet_id], lazy="joined")
    to_pet = relationship("Pet", foreign_keys=[to_pet_id], lazy="joined")


# ---------------------------------------------------------------------------
# 7) Message
# ---------------------------------------------------------------------------
class Message(Base):
    __tablename__ = "messages"

    id: Mapped[uuid.UUID] = mapped_column(UUIDType(), primary_key=True, default=_uuid)
    match_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("matches.id"), nullable=False)
    sender_user_id: Mapped[uuid.UUID] = mapped_column(UUIDType(), ForeignKey("users.id"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
