# File: backend/app/routes/pet_routes.py
from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.db import get_db
from app.models import Pet, User
from app.schemas import PetCreate, PetOut, PetUpdate

router = APIRouter(prefix="/pets", tags=["pets"])


@router.post("", response_model=PetOut, status_code=status.HTTP_201_CREATED)
async def create_pet(
    body: PetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pet = Pet(
        owner_id=current_user.id,
        name=body.name,
        species=body.species,
        breed=body.breed,
        age_months=body.age_months,
        size_class=body.size_class,
        energy_level=body.energy_level,
        temperament_tags=body.temperament_tags,
        vaccination_verified=body.vaccination_verified,
        aggression_flag=body.aggression_flag,
        latitude=body.latitude,
        longitude=body.longitude,
        photos=body.photos,
    )
    db.add(pet)
    await db.commit()
    await db.refresh(pet)
    return pet


@router.get("/me", response_model=list[PetOut])
async def list_my_pets(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Pet).where(Pet.owner_id == current_user.id).order_by(Pet.created_at.desc())
    )
    return result.scalars().all()


@router.put("/{pet_id}", response_model=PetOut)
async def update_pet(
    pet_id: uuid.UUID,
    body: PetUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(select(Pet).where(Pet.id == pet_id))
    pet = result.scalar_one_or_none()
    if not pet:
        raise HTTPException(status_code=404, detail="Pet not found")
    if pet.owner_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your pet")

    update_data = body.model_dump(exclude_unset=True)
    for field_name, value in update_data.items():
        setattr(pet, field_name, value)

    await db.commit()
    await db.refresh(pet)
    return pet
