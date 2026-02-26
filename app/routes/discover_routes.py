# File: backend/app/routes/discover_routes.py
"""
GET /discover — runs the full hybrid constrained matching pipeline.
Query params: pet_id, radius_km, k, debug, require_vaccination, require_verified_owner
"""
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.auth import get_current_user
from app.config import DEFAULT_RADIUS_KM, DEFAULT_TOP_K
from app.db import get_db
from app.matching import PetSnapshot, discover
from app.models import Block, Pet, Swipe, User
from app.schemas import DiscoverResult, OwnerInfo, PetOut, PetWithOwner, ScoreBreakdown

router = APIRouter(tags=["discovery"])


def _pet_to_snapshot(pet: Pet) -> PetSnapshot:
    return PetSnapshot(
        id=pet.id,
        owner_id=pet.owner_id,
        species=pet.species,
        size_class=pet.size_class,
        energy_level=pet.energy_level,
        temperament_tags=pet.temperament_tags or [],
        vaccination_verified=pet.vaccination_verified,
        aggression_flag=pet.aggression_flag,
        latitude=pet.latitude,
        longitude=pet.longitude,
        owner_is_verified=pet.owner.is_verified if pet.owner else False,
    )


@router.get("/discover", response_model=list[DiscoverResult])
async def discover_pets(
    pet_id: uuid.UUID = Query(..., description="Your pet's ID"),
    radius_km: float = Query(DEFAULT_RADIUS_KM, ge=0.1, le=100),
    k: int = Query(DEFAULT_TOP_K, ge=1, le=100),
    debug: int = Query(0, ge=0, le=1),
    require_vaccination: bool = Query(False),
    require_verified_owner: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Load target pet
    result = await db.execute(
        select(Pet).options(joinedload(Pet.owner)).where(Pet.id == pet_id)
    )
    target_pet = result.unique().scalar_one_or_none()
    if not target_pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    if target_pet.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your pet")

    # Load all other pets (MVP: full scan — fine for small dataset)
    all_result = await db.execute(select(Pet).options(joinedload(Pet.owner)))
    all_pets_orm = all_result.unique().scalars().all()

    # Load already-swiped pet IDs to exclude from discovery
    swiped_result = await db.execute(
        select(Swipe.to_pet_id).where(Swipe.from_pet_id == pet_id)
    )
    already_swiped: set[uuid.UUID] = {row[0] for row in swiped_result.all()}

    # Build snapshots (exclude already swiped)
    target_snap = _pet_to_snapshot(target_pet)
    candidate_snaps = [
        _pet_to_snapshot(p) for p in all_pets_orm
        if p.id != pet_id and p.id not in already_swiped
    ]

    # Load block pairs
    block_result = await db.execute(select(Block))
    blocks = block_result.scalars().all()
    block_pairs: set[tuple[uuid.UUID, uuid.UUID]] = {
        (b.blocker_user_id, b.blocked_user_id) for b in blocks
    }

    # Run matching pipeline
    scored = discover(
        target=target_snap,
        all_pets=candidate_snaps,
        block_pairs=block_pairs,
        radius_km=radius_km,
        k=k,
        require_vaccination=require_vaccination,
        require_verified_owner=require_verified_owner,
    )

    # Map scored results back to ORM pets for response
    pet_map: dict[uuid.UUID, Pet] = {p.id: p for p in all_pets_orm}
    results: list[DiscoverResult] = []

    for sc in scored:
        orm_pet = pet_map.get(sc.pet_id)
        if not orm_pet:
            continue

        pet_out = PetWithOwner.model_validate(orm_pet)
        if orm_pet.owner:
            pet_out.owner = OwnerInfo(
                id=orm_pet.owner.id,
                is_verified=orm_pet.owner.is_verified,
                avatar_url=orm_pet.owner.avatar_url,
            )

        debug_info = None
        if debug:
            debug_info = ScoreBreakdown(
                distance_km=sc.distance_km,
                similarity=sc.similarity,
                distance_penalty=sc.distance_penalty,
                final_score=sc.final_score,
            )

        results.append(DiscoverResult(pet=pet_out, score=sc.final_score, debug=debug_info))

    return results
