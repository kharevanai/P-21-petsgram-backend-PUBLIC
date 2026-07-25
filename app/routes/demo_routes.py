# File: backend/app/routes/demo_routes.py
from __future__ import annotations

import os
import secrets

from anyio import to_thread
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.db import get_db
from app.models import Block, Match, Message, Pet, Report, Swipe, User

router = APIRouter(tags=["demo"])

# Demo identity: exactly this email, or any @petsmatch.test bot. Everyone else
# is a real user and must survive the reset untouched.
DEMO_EMAIL = "van@petsmatch.app"
DEMO_BOT_SUFFIX = "@petsmatch.test"


@router.post("/demo/reset")
async def demo_reset(
    x_demo_secret: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
):
    """Reset demo data to the seeded baseline. Real users are never touched.

    Deletes every Swipe, Match, and Message where BOTH sides belong to demo
    users, then rebuilds the baseline matches and pending inbound likes for
    van's pets Sunny and Luna with the same helper seed.py uses. Idempotent.
    """
    expected = os.getenv("DEMO_RESET_SECRET")
    if not expected:
        # Fail closed: without the env var the endpoint does nothing.
        raise HTTPException(status_code=503, detail="Demo reset not configured")
    if x_demo_secret is None or not secrets.compare_digest(
        x_demo_secret.encode(), expected.encode()
    ):
        raise HTTPException(status_code=403, detail="Forbidden")

    import seed  # sync seed script at the backend root

    demo_user_ids = (
        await db.execute(
            select(User.id).where(
                or_(
                    User.email == DEMO_EMAIL,
                    User.email.like(f"%{DEMO_BOT_SUFFIX}"),
                )
            )
        )
    ).scalars().all()

    if not demo_user_ids:
        # Cold path (fresh database): run the full sync seed in a worker
        # thread so the event loop stays free. Seed commits on its own engine,
        # so release our read transaction first. allow_drop=False so a stray
        # RESET_DB=1 in the server env can never drop real users' tables.
        await db.rollback()
        await to_thread.run_sync(seed.main, False)
    else:
        # Normal path, one transaction: wipe rows where both sides are demo.
        # Anything touching a real user on either side survives (field data).
        demo_pet_ids = (
            await db.execute(select(Pet.id).where(Pet.owner_id.in_(demo_user_ids)))
        ).scalars().all()

        demo_match_ids = select(Match.id).where(
            Match.user_a_id.in_(demo_user_ids),
            Match.user_b_id.in_(demo_user_ids),
        )
        await db.execute(delete(Message).where(Message.match_id.in_(demo_match_ids)))
        await db.execute(
            delete(Match).where(
                Match.user_a_id.in_(demo_user_ids),
                Match.user_b_id.in_(demo_user_ids),
            )
        )
        await db.execute(
            delete(Swipe).where(
                Swipe.from_pet_id.in_(demo_pet_ids),
                Swipe.to_pet_id.in_(demo_pet_ids),
            )
        )
        # Blocks and reports created while demoing those buttons would
        # otherwise pile up and silently shrink the discover stack forever.
        await db.execute(
            delete(Block).where(
                Block.blocker_user_id.in_(demo_user_ids),
                Block.blocked_user_id.in_(demo_user_ids),
            )
        )
        await db.execute(
            delete(Report).where(
                Report.reporter_user_id.in_(demo_user_ids),
                Report.reported_user_id.in_(demo_user_ids),
            )
        )

        # Rebuild the baseline (20 matches + 3 pending likes) with the shared
        # seed helper so the celebration and liked-you row work again.
        van_id = (
            await db.execute(select(User.id).where(User.email == DEMO_EMAIL))
        ).scalar_one_or_none()
        if van_id is not None:
            # joinedload(owner): the baseline helper builds PetSnapshots,
            # which read pet.owner, and AsyncSession cannot lazy-load.
            result = await db.execute(
                select(Pet)
                .options(joinedload(Pet.owner))
                .where(Pet.owner_id == van_id)
            )
            van_pets = result.scalars().all()

            # Repair pass, same transaction as the wipe. Only demo-owned
            # rows are ever touched here (van_pets by owner_id == van_id,
            # bot_pets by owner_id in demo_user_ids below).
            # Van's pets snap back to the canonical species/breed/photos
            # from seed.VAN_PETS, which is what turns Luna into a cat.
            for pet in van_pets:
                canon = seed.VAN_PETS.get(pet.name)
                if canon is not None:
                    pet.species = canon["species"]
                    pet.breed = canon["breed"]
                    pet.photos = list(canon["photos"])

            bot_pets = (
                await db.execute(
                    select(Pet)
                    .options(joinedload(Pet.owner))
                    .where(
                        Pet.owner_id.in_(demo_user_ids),
                        Pet.owner_id != van_id,
                    ).order_by(Pet.created_at, Pet.id)
                )
            ).scalars().all()

            # Bot pets whose hero (first) photo is a /uploads URL (those are
            # reserved for van's pets) or duplicates another demo pet's hero
            # get fresh photos from the shared seed helper, so the discover
            # stack never repeats card art. Walk in creation order so
            # reassignment is deterministic across resets.
            seen_heroes = {p.photos[0] for p in van_pets if p.photos}
            for pet in bot_pets:
                hero = pet.photos[0] if pet.photos else None
                if hero is not None and ("/uploads/" in hero or hero in seen_heroes):
                    pet.photos = seed.assign_bot_photos(pet)
                if pet.photos:
                    seen_heroes.add(pet.photos[0])

            vans = {p.name: p for p in van_pets}
            sunny, luna = vans.get("Sunny"), vans.get("Luna")
            if sunny is not None and luna is not None:
                # Any order works: create_demo_baseline ranks the pool by
                # match score itself, so warm resets and the cold seed always
                # rebuild the identical baseline.
                bot_dogs = [
                    p for p in bot_pets
                    if p.species == "dog" and not p.aggression_flag
                ]
                # Luna is a cat after the repair pass above: pass the bot cats
                # so her baseline matches are cats whenever enough exist. The
                # helper falls back to the dog slice on cat-poor databases.
                bot_cats = [
                    p for p in bot_pets
                    if p.species == "cat" and not p.aggression_flag
                ]
                seed.create_demo_baseline(db, sunny, luna, bot_dogs, bot_cats)

    # Photo URLs are born public on the server: seed reads ASSET_BASE_URL from
    # env (set to the Render URL there), so no rewrite pass is needed here.

    counts = {}
    for key, model in (
        ("users", User),
        ("pets", Pet),
        ("swipes", Swipe),
        ("matches", Match),
        ("messages", Message),
    ):
        counts[key] = (
            await db.execute(select(func.count()).select_from(model))
        ).scalar_one()

    await db.commit()
    return {"status": "ok", **counts}
