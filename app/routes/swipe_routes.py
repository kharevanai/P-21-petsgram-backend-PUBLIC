# File: backend/app/routes/swipe_routes.py
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.auth import get_current_user
from app.db import get_db
from app.models import Block, Match, Pet, Swipe, User
from app.schemas import OwnerInfo, PetWithOwner, SwipeCreate, SwipeOut

router = APIRouter(prefix="/swipes", tags=["swipes"])


@router.post("", response_model=SwipeOut, status_code=status.HTTP_201_CREATED)
async def create_swipe(
    body: SwipeCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify ownership of from_pet
    result = await db.execute(select(Pet).where(Pet.id == body.from_pet_id))
    from_pet = result.scalar_one_or_none()
    if not from_pet or from_pet.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your pet")

    # Check for duplicate swipe
    existing = await db.execute(
        select(Swipe).where(
            and_(Swipe.from_pet_id == body.from_pet_id, Swipe.to_pet_id == body.to_pet_id)
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Already swiped on this pet")

    # Create swipe
    swipe = Swipe(
        from_pet_id=body.from_pet_id,
        to_pet_id=body.to_pet_id,
        decision=body.decision,
    )
    db.add(swipe)
    await db.flush()

    matched = False
    match_id = None

    # Check for mutual like → create match
    if body.decision == "like":
        reciprocal = await db.execute(
            select(Swipe).where(
                and_(
                    Swipe.from_pet_id == body.to_pet_id,
                    Swipe.to_pet_id == body.from_pet_id,
                    Swipe.decision == "like",
                )
            )
        )
        if reciprocal.scalar_one_or_none():
            # Load to_pet for owner info
            to_result = await db.execute(select(Pet).where(Pet.id == body.to_pet_id))
            to_pet = to_result.scalar_one_or_none()

            if to_pet:
                match = Match(
                    pet_a_id=body.from_pet_id,
                    pet_b_id=body.to_pet_id,
                    user_a_id=from_pet.owner_id,
                    user_b_id=to_pet.owner_id,
                    status="matched",
                )
                db.add(match)
                await db.flush()
                matched = True
                match_id = match.id

    await db.commit()

    return SwipeOut(
        id=swipe.id,
        from_pet_id=swipe.from_pet_id,
        to_pet_id=swipe.to_pet_id,
        decision=swipe.decision,
        created_at=swipe.created_at,
        matched=matched,
        match_id=match_id,
    )


@router.get("/liked-you", response_model=list[PetWithOwner])
async def liked_you(
    pet_id: uuid.UUID = Query(..., description="Your pet's ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Pets that liked my pet where I have not swiped back yet (pending inbound likes)."""
    # Verify ownership of the pet
    my_pet_result = await db.execute(select(Pet).where(Pet.id == pet_id))
    my_pet = my_pet_result.scalar_one_or_none()
    if not my_pet or my_pet.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your pet")

    # Pets that liked my pet
    inbound_result = await db.execute(
        select(Swipe.from_pet_id).where(
            and_(Swipe.to_pet_id == pet_id, Swipe.decision == "like")
        )
    )
    inbound_ids = {row[0] for row in inbound_result.all()}

    # Pets I have already swiped on (either direction) are not pending
    outbound_result = await db.execute(
        select(Swipe.to_pet_id).where(Swipe.from_pet_id == pet_id)
    )
    outbound_ids = {row[0] for row in outbound_result.all()}

    pending_ids = inbound_ids - outbound_ids
    if not pending_ids:
        return []

    # Load the pending pets with their owner, excluding blocked pairs
    block_result = await db.execute(select(Block))
    blocks = block_result.scalars().all()
    block_pairs = {(b.blocker_user_id, b.blocked_user_id) for b in blocks}

    pets_result = await db.execute(
        select(Pet).options(joinedload(Pet.owner)).where(Pet.id.in_(pending_ids))
    )
    pets = pets_result.unique().scalars().all()

    out: list[PetWithOwner] = []
    for pet in pets:
        # Skip if either user blocked the other
        if pet.owner and (
            (current_user.id, pet.owner_id) in block_pairs
            or (pet.owner_id, current_user.id) in block_pairs
        ):
            continue
        pet_out = PetWithOwner.model_validate(pet)
        if pet.owner:
            pet_out.owner = OwnerInfo(
                id=pet.owner.id,
                is_verified=pet.owner.is_verified,
                avatar_url=pet.owner.avatar_url,
            )
        out.append(pet_out)

    return out
