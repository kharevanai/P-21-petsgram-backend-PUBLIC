# File: backend/app/schemas.py
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------
class RegisterRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: uuid.UUID
    email: str
    is_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Pet
# ---------------------------------------------------------------------------
class PetCreate(BaseModel):
    name: str = Field(max_length=100)
    species: Literal["dog", "cat", "other"]
    breed: str | None = None
    age_months: int = Field(ge=0)
    size_class: Literal["xs", "s", "m", "l", "xl"]
    energy_level: int = Field(ge=1, le=5)
    temperament_tags: list[str] = Field(default_factory=list)
    vaccination_verified: bool = False
    aggression_flag: bool = False
    latitude: float
    longitude: float
    photos: list[str] = Field(default_factory=list)


class PetUpdate(BaseModel):
    name: str | None = None
    breed: str | None = None
    age_months: int | None = None
    size_class: Literal["xs", "s", "m", "l", "xl"] | None = None
    energy_level: int | None = Field(default=None, ge=1, le=5)
    temperament_tags: list[str] | None = None
    vaccination_verified: bool | None = None
    aggression_flag: bool | None = None
    latitude: float | None = None
    longitude: float | None = None
    photos: list[str] | None = None


class PetOut(BaseModel):
    id: uuid.UUID
    owner_id: uuid.UUID
    name: str
    species: str
    breed: str | None
    age_months: int
    size_class: str
    energy_level: int
    temperament_tags: list[str] | None
    vaccination_verified: bool
    aggression_flag: bool
    latitude: float
    longitude: float
    photos: list[str] | None
    created_at: datetime

    model_config = {"from_attributes": True}


class OwnerInfo(BaseModel):
    id: uuid.UUID
    is_verified: bool
    avatar_url: str | None = None

    model_config = {"from_attributes": True}


class PetWithOwner(PetOut):
    owner: OwnerInfo | None = None


# ---------------------------------------------------------------------------
# Discovery (matching result)
# ---------------------------------------------------------------------------
class ScoreBreakdown(BaseModel):
    distance_km: float
    similarity: float
    distance_penalty: float
    final_score: float
    passed_hard: bool = True
    passed_safety: bool = True


class DiscoverResult(BaseModel):
    pet: PetWithOwner
    score: float
    debug: ScoreBreakdown | None = None


# ---------------------------------------------------------------------------
# Swipe
# ---------------------------------------------------------------------------
class SwipeCreate(BaseModel):
    from_pet_id: uuid.UUID
    to_pet_id: uuid.UUID
    decision: Literal["like", "pass"]


class SwipeOut(BaseModel):
    id: uuid.UUID
    from_pet_id: uuid.UUID
    to_pet_id: uuid.UUID
    decision: str
    created_at: datetime
    matched: bool = False
    match_id: uuid.UUID | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Match
# ---------------------------------------------------------------------------
class MatchOut(BaseModel):
    id: uuid.UUID
    pet_a_id: uuid.UUID
    pet_b_id: uuid.UUID
    user_a_id: uuid.UUID
    user_b_id: uuid.UUID
    status: str
    created_at: datetime
    pet_a: PetOut | None = None
    pet_b: PetOut | None = None

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Message
# ---------------------------------------------------------------------------
class MessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)


class MessageOut(BaseModel):
    id: uuid.UUID
    match_id: uuid.UUID
    sender_user_id: uuid.UUID
    body: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ---------------------------------------------------------------------------
# Safety
# ---------------------------------------------------------------------------
class BlockCreate(BaseModel):
    blocked_user_id: uuid.UUID


class BlockOut(BaseModel):
    id: uuid.UUID
    blocker_user_id: uuid.UUID
    blocked_user_id: uuid.UUID

    model_config = {"from_attributes": True}


class ReportCreate(BaseModel):
    reported_user_id: uuid.UUID
    reason: str = Field(max_length=255)
    details: str | None = None


class ReportOut(BaseModel):
    id: uuid.UUID
    reporter_user_id: uuid.UUID
    reported_user_id: uuid.UUID
    reason: str
    details: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
