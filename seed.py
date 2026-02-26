# File: backend/seed.py
"""
Seed script: creates 10 users, 20 pets around NYC (40.7128, -74.0060).
Run: docker compose exec backend python seed.py
"""
import os
import random
import uuid
import urllib.request
import json

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

# Must import Base and all models so metadata is populated
from app.db import Base
from app.models import User, Pet  # noqa: F401
from app.auth import hash_password

_raw_url = os.getenv(
    "DATABASE_URL",
    "postgresql://petsgram:petsgram_secret@db:5432/petsgram",
)
# Fix Render's postgres:// and strip asyncpg driver
SYNC_URL = _raw_url.replace("postgres://", "postgresql://", 1) if _raw_url.startswith("postgres://") else _raw_url
SYNC_URL = SYNC_URL.replace("postgresql+asyncpg://", "postgresql://")

# NYC center
BASE_LAT = 40.7128
BASE_LON = -74.0060

SPECIES_OPTIONS = ["dog", "dog", "dog", "dog", "cat", "cat", "cat", "dog", "cat", "other"]
SIZE_OPTIONS = ["xs", "s", "m", "l", "xl"]
TAGS = ["friendly", "shy", "playful", "calm", "energetic", "protective", "curious", "independent"]

# Map our breed names to dog.ceo API breed slugs
DOG_BREED_SLUGS = {
    "Labrador": "labrador",
    "Golden Retriever": "retriever/golden",
    "Bulldog": "bulldog/english",
    "Poodle": "poodle/standard",
    "Beagle": "beagle",
    "Husky": "husky",
    "Corgi": "corgi/cardigan",
    "Dachshund": "dachshund",
}
DOG_BREEDS = list(DOG_BREED_SLUGS.keys())
CAT_BREEDS = ["Persian", "Siamese", "Maine Coon", "Bengal", "Ragdoll", "Sphynx", "British Shorthair"]
DOG_NAMES = ["Max", "Buddy", "Charlie", "Cooper", "Rocky", "Bear", "Duke", "Tucker", "Zeus", "Finn",
             "Milo", "Jack", "Leo", "Ollie", "Teddy", "Loki", "Koda", "Beau", "Ace", "Bruno"]
CAT_NAMES = ["Luna", "Milo", "Oliver", "Simba", "Cleo", "Nala", "Whiskers", "Shadow", "Ginger", "Felix",
             "Salem", "Pepper", "Mocha", "Toby", "Ziggy", "Socks", "Misty", "Patches", "Oreo", "Boots"]
OTHER_NAMES = ["Rex", "Coco", "Spike", "Ziggy"]

# One consistent avatar per user — randomuser.me portraits (static URLs)
USER_AVATARS = [
    "https://randomuser.me/api/portraits/women/44.jpg",
    "https://randomuser.me/api/portraits/men/32.jpg",
    "https://randomuser.me/api/portraits/women/68.jpg",
    "https://randomuser.me/api/portraits/men/75.jpg",
    "https://randomuser.me/api/portraits/women/12.jpg",
    "https://randomuser.me/api/portraits/men/22.jpg",
    "https://randomuser.me/api/portraits/women/89.jpg",
    "https://randomuser.me/api/portraits/men/45.jpg",
    "https://randomuser.me/api/portraits/women/55.jpg",
    "https://randomuser.me/api/portraits/men/60.jpg",
]


def jitter(base: float, max_offset: float = 0.05) -> float:
    """Add small random offset to lat/lon (~5 km range)."""
    return base + random.uniform(-max_offset, max_offset)


def fetch_dog_photos(breed_slug: str, count: int) -> list[str]:
    """Fetch real dog photos from dog.ceo API (static URLs, same every time for same breed)."""
    try:
        url = f"https://dog.ceo/api/breed/{breed_slug}/images"
        with urllib.request.urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read())
            images = data.get("message", [])
            if len(images) >= count:
                # Use deterministic slice (not random) so same photos every run
                return images[:count]
            return images[:count] if images else []
    except Exception as e:
        print(f"  Warning: Could not fetch dog photos for {breed_slug}: {e}")
        return []


CAT_PHOTO_POOL = [
    "https://cdn2.thecatapi.com/images/5kd.jpg",
    "https://cdn2.thecatapi.com/images/7jg.jpg",
    "https://cdn2.thecatapi.com/images/9vd.jpg",
    "https://cdn2.thecatapi.com/images/abu.jpg",
    "https://cdn2.thecatapi.com/images/bji.jpg",
    "https://cdn2.thecatapi.com/images/bok.jpg",
    "https://cdn2.thecatapi.com/images/bpc.jpg",
    "https://cdn2.thecatapi.com/images/c6s.jpg",
    "https://cdn2.thecatapi.com/images/d7j.jpg",
    "https://cdn2.thecatapi.com/images/MTcyODgwMQ.png",
    "https://cdn2.thecatapi.com/images/e7-hS3gey.jpg",
    "https://cdn2.thecatapi.com/images/-R_ccKPYo.jpg",
    "https://cdn2.thecatapi.com/images/J2qM5HR5K.jpg",
    "https://cdn2.thecatapi.com/images/C0YfrgcOD.jpg",
    "https://cdn2.thecatapi.com/images/nT3k2rSnU.png",
    "https://cdn2.thecatapi.com/images/AYfFc4vOB.jpg",
    "https://cdn2.thecatapi.com/images/Pqtwt4FCq.jpg",
    "https://cdn2.thecatapi.com/images/28JWnlpYH.jpg",
    "https://cdn2.thecatapi.com/images/iRMmnkFTl.png",
    "https://cdn2.thecatapi.com/images/tSbM4vHB_.png",
    "https://cdn2.thecatapi.com/images/0XYvRd7oD.jpg",
    "https://cdn2.thecatapi.com/images/3es.jpg",
    "https://cdn2.thecatapi.com/images/a4f.jpg",
    "https://cdn2.thecatapi.com/images/b1l.jpg",
    "https://cdn2.thecatapi.com/images/bh2.jpg",
    "https://cdn2.thecatapi.com/images/cnb.jpg",
    "https://cdn2.thecatapi.com/images/d87.jpg",
    "https://cdn2.thecatapi.com/images/e1t.jpg",
    "https://cdn2.thecatapi.com/images/MTUxMjQ0MQ.jpg",
    "https://cdn2.thecatapi.com/images/MTUxNjYxNQ.jpg",
    "https://cdn2.thecatapi.com/images/MTUzMDk5MQ.jpg",
    "https://cdn2.thecatapi.com/images/MTU0MDk4OQ.jpg",
    "https://cdn2.thecatapi.com/images/MTU4OTczMA.jpg",
    "https://cdn2.thecatapi.com/images/MTYwMjI2OA.jpg",
    "https://cdn2.thecatapi.com/images/MTYxNjcxNA.jpg",
    "https://cdn2.thecatapi.com/images/MTY3ODIyMQ.jpg",
    "https://cdn2.thecatapi.com/images/MTcyNzM1MQ.jpg",
    "https://cdn2.thecatapi.com/images/MTc2MTM4NA.jpg",
    "https://cdn2.thecatapi.com/images/MTc5MTExMA.jpg",
    "https://cdn2.thecatapi.com/images/MjAxMjc1Ng.jpg",
]


def fetch_cat_photos_unused(count: int) -> list[str]:
    """Unused — cat API requires User-Agent from containers."""
    return []


# Pre-fetch all dog breed photos so each pet of the same breed gets unique photos
_dog_photo_cache: dict[str, list[str]] = {}
_dog_photo_index: dict[str, int] = {}


def get_dog_photos(breed: str, count: int) -> list[str]:
    slug = DOG_BREED_SLUGS.get(breed, "labrador")
    if slug not in _dog_photo_cache:
        print(f"  Fetching {breed} ({slug}) photos...")
        _dog_photo_cache[slug] = fetch_dog_photos(slug, 50)  # fetch plenty
        _dog_photo_index[slug] = 0
    idx = _dog_photo_index[slug]
    photos = _dog_photo_cache[slug][idx:idx + count]
    _dog_photo_index[slug] = idx + count
    return photos


_cat_photo_index = 0


def get_cat_photos(count: int) -> list[str]:
    global _cat_photo_index
    photos = CAT_PHOTO_POOL[_cat_photo_index:_cat_photo_index + count]
    _cat_photo_index += count
    return photos


def main():
    engine = create_engine(SYNC_URL)

    with Session(engine) as session:
        # Check if data already exists
        existing = session.query(User).first()
        if existing:
            # Backfill avatar_url for users that don't have one
            users_without_avatar = session.query(User).filter(User.avatar_url.is_(None)).all()
            if users_without_avatar:
                print(f"Backfilling avatar_url for {len(users_without_avatar)} users...")
                for u in users_without_avatar:
                    # Match by email pattern to assign correct avatar
                    try:
                        idx = int(u.email.replace("user", "").split("@")[0]) - 1
                        if 0 <= idx < len(USER_AVATARS):
                            u.avatar_url = USER_AVATARS[idx]
                    except (ValueError, IndexError):
                        u.avatar_url = USER_AVATARS[0]  # fallback
                session.commit()
                print("Avatar backfill done.")
            else:
                print("Seed data already exists. Skipping.")
            return

        users: list[User] = []
        for i in range(10):
            u = User(
                id=uuid.uuid4(),
                email=f"user{i+1}@petsgram.test",
                password_hash=hash_password("password123"),
                is_verified=i < 7,  # first 7 are verified
                avatar_url=USER_AVATARS[i],
            )
            users.append(u)
            session.add(u)

        session.flush()
        print(f"Created {len(users)} users")

        print("Fetching real pet photos from APIs...")
        pets: list[Pet] = []
        for i in range(20):
            owner = users[i % 10]  # 2 pets per owner
            species = SPECIES_OPTIONS[i % len(SPECIES_OPTIONS)]

            if species == "dog":
                name = DOG_NAMES[i % len(DOG_NAMES)]
                breed = DOG_BREEDS[i % len(DOG_BREEDS)]
            elif species == "cat":
                name = CAT_NAMES[i % len(CAT_NAMES)]
                breed = random.choice(CAT_BREEDS)
            else:
                name = OTHER_NAMES[i % len(OTHER_NAMES)]
                breed = "Iguana"

            # Vary size and energy
            size = SIZE_OPTIONS[i % len(SIZE_OPTIONS)]
            energy = (i % 5) + 1  # 1-5

            # Pick 2-3 random temperament tags
            num_tags = random.randint(2, 3)
            tags = random.sample(TAGS, num_tags)

            # Most pets vaccinated, a few not
            vaccinated = i not in (3, 7, 15)
            # One pet with aggression flag
            aggressive = i == 12

            # Fetch real pet photos from APIs
            num_photos = random.randint(3, 5)
            if species == "dog":
                photos = get_dog_photos(breed, num_photos)
            elif species == "cat":
                photos = get_cat_photos(num_photos)
            else:
                # For "other" species, use random dog photos as fallback
                photos = get_dog_photos("Labrador", num_photos)

            # Fallback if API failed
            if not photos:
                photos = [f"https://placedog.net/500/500?id={i * 10 + j}" for j in range(num_photos)]

            p = Pet(
                id=uuid.uuid4(),
                owner_id=owner.id,
                name=name,
                species=species,
                breed=breed,
                age_months=random.randint(3, 120),
                size_class=size,
                energy_level=energy,
                temperament_tags=tags,
                vaccination_verified=vaccinated,
                aggression_flag=aggressive,
                latitude=jitter(BASE_LAT),
                longitude=jitter(BASE_LON),
                photos=photos,
            )
            pets.append(p)
            session.add(p)

        session.commit()
        print(f"Created {len(pets)} pets")

        # Print summary
        print("\n--- Seed Data Summary ---")
        for u in users:
            owned = [p for p in pets if p.owner_id == u.id]
            pet_names = ", ".join(f"{p.name} ({p.species}/{p.size_class}, {len(p.photos)} photos)" for p in owned)
            print(f"  {u.email} [verified={u.is_verified}] -> {pet_names}")

        print(f"\nLogin with any user: email=user1@petsgram.test password=password123")
        print("Done!")


if __name__ == "__main__":
    main()
