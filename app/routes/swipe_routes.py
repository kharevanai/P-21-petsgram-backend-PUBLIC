# File: backend/app/routes/swipe_routes.py
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.db import get_db
from app.models import Match, Pet, Swipe, User
from app.schemas import SwipeCreate, SwipeOut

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
