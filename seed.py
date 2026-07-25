# File: backend/seed.py
"""
Seed script: creates 20 users, 41 pets around NYC (dogs and cats on curated 4K photos).
Demo login: van@petsmatch.app / password123 (bots: bot1..bot19@petsmatch.test / password123).
van@petsmatch.app owns Sunny + Luna, who start with 20 matches (10 each) plus a few
pending inbound likes so the match-celebration stays testable.
Run (local SQLite): python seed.py
"""
import os
import random
import uuid

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

# Must import Base and all models so metadata is populated
from app.db import Base
from app.models import User, Pet  # noqa: F401
from app.auth import hash_password

from app.config import DATABASE_URL_SYNC
SYNC_URL = DATABASE_URL_SYNC

# NYC center
BASE_LAT = 40.7128
BASE_LON = -74.0060

SPECIES_OPTIONS = ["dog", "dog", "dog", "dog", "cat", "cat", "cat", "dog", "cat", "other"]
SIZE_OPTIONS = ["xs", "s", "m", "l", "xl"]
TAGS = ["friendly", "shy", "playful", "calm", "energetic", "protective", "curious", "independent"]

# Our own realistic HD photos served from the backend at /uploads. Used as the
# HERO (first) photo per species so the app card shows a real, on-brand image.
# Override ASSET_BASE_URL to the Mac's LAN IP when testing on a physical device.
ASSET_BASE_URL = os.getenv("ASSET_BASE_URL", "http://127.0.0.1:8000")
LOCAL_HERO_PHOTO = {
    "dog": f"{ASSET_BASE_URL}/uploads/dog_golden.png",
    "cat": f"{ASSET_BASE_URL}/uploads/cat_tabby.png",
    "other": f"{ASSET_BASE_URL}/uploads/bird_cockatiel.png",
}

# Curated 4K dog photos (Unsplash CDN). Every photo id below was verified
# to return HTTP 200 before landing here. w=3840 = 4K width, CDN resizes.
def _u(pid: str) -> str:
    return f"https://images.unsplash.com/{pid}?auto=format&fit=crop&w=3840&q=80"


DOG_PHOTO_POOLS = {
    "Golden Retriever": [
        _u("photo-1552053831-71594a27632d"),
        _u("photo-1561037404-61cd46aa615b"),
        _u("photo-1601979031925-424e53b6caaa"),
        _u("photo-1633722715463-d30f4f325e24"),
        _u("photo-1612774412771-005ed8e861d2"),
        _u("photo-1576201836106-db1758fd1c97"),
        _u("photo-1587300003388-59208cc962cb"),
    ],
    "Labrador Retriever": [
        _u("photo-1543466835-00a7907e9de1"),
        _u("photo-1518717758536-85ae29035b6d"),
        _u("photo-1591160690555-5debfba289f0"),
        _u("photo-1534361960057-19889db9621e"),
        _u("photo-1605897472359-85e4b94d685d"),
    ],
    "Siberian Husky": [
        _u("photo-1605568427561-40dd23c2acea"),
        _u("photo-1547407139-3c921a66005c"),
        _u("photo-1590419690008-905895e8fe0d"),
        _u("photo-1617895153857-82fe79adfcd4"),
        _u("photo-1548199973-03cce0bbc87b"),
    ],
    "Beagle": [
        _u("photo-1505628346881-b72b27e84530"),
        _u("photo-1611003228941-98852ba62227"),
        _u("photo-1612195583950-b8fd34c87093"),
        _u("photo-1530281700549-e82e7bf110d6"),
    ],
    "Corgi": [
        _u("photo-1612536057832-2ff7ead58194"),
        _u("photo-1546975490-e8b92a360b24"),
        _u("photo-1519098901909-b1553a1190af"),
        _u("photo-1537151625747-768eb6cf92b2"),
    ],
    "French Bulldog": [
        _u("photo-1583337130417-3346a1be7dee"),
        _u("photo-1583512603805-3cc6b41f3edb"),
        _u("photo-1583511655857-d19b40a7a54e"),
        _u("photo-1583511666407-5f06533f2113"),
    ],
    "Pug": [
        _u("photo-1517849845537-4d257902454a"),
        _u("photo-1592754862816-1a21a4ea2281"),
        _u("photo-1518020382113-a7e8fc38eac9"),
        _u("photo-1575859431774-2e57ed632664"),
    ],
    "Shiba Inu": [
        _u("photo-1596492784531-6e6eb5ea9993"),
        _u("photo-1560807707-8cc77767d783"),
        _u("photo-1541364983171-a8ba01e95cfc"),
        _u("photo-1568393691622-c7ba131d63b4"),
    ],
    "Mixed": [
        _u("photo-1507146426996-ef05306b995a"),
        _u("photo-1477884213360-7e9d7dcc1e48"),
        _u("photo-1568572933382-74d440642117"),
        _u("photo-1558788353-f76d92427f16"),
        _u("photo-1588943211346-0908a1fb0b01"),
        _u("photo-1597633425046-08f5110420b5"),
        _u("photo-1598133894008-61f7fdb8cc3a"),
        _u("photo-1593134257782-e89567b7718a"),
    ],
}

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


# Curated 4K cat photos per breed (Unsplash CDN), same shape as the dog
# pools. Every photo id below was verified to return HTTP 200 before landing
# here. No photo id is reused across any pool, dog or cat.
CAT_PHOTO_POOLS = {
    "Siamese": [
        _u("photo-1514888286974-6c03e2ca1dba"),
        _u("photo-1533738363-b7f9aef128ce"),
        _u("photo-1573865526739-10659fec78a5"),
        _u("photo-1592194996308-7b43878e84a6"),
    ],
    "Maine Coon": [
        _u("photo-1518791841217-8f162f1e1131"),
        _u("photo-1561948955-570b270e7c36"),
        _u("photo-1495360010541-f48722b34f7d"),
        _u("photo-1519052537078-e6302a4968d4"),
    ],
    "Bengal": [
        _u("photo-1543852786-1cf6624b9987"),
        _u("photo-1574158622682-e40e69881006"),
        _u("photo-1596854407944-bf87f6fdd49e"),
        _u("photo-1478098711619-5ab0b478d6e6"),
    ],
    "British Shorthair": [
        _u("photo-1548247416-ec66f4900b2e"),
        _u("photo-1513245543132-31f507417b26"),
        _u("photo-1529778873920-4da4926a72c2"),
        _u("photo-1526336024174-e58f5cdd8e13"),
    ],
}

# Bird carousel photos shown after the local /uploads hero (verified 200).
BIRD_PHOTO_POOL = [
    _u("photo-1552728089-57bdde30beb3"),
    _u("photo-1444464666168-49d633b86797"),
    _u("photo-1480044965905-02098d419e96"),
]

# Canonical species/breed/photos for van's three pets. The cold seed and the
# warm reset repair pass (demo_routes) both read this, so Luna stays a cat
# with the same photos everywhere. photos[0] is the local /uploads hero so
# the cards render even when Unsplash is unreachable.
VAN_PETS = {
    "Sunny": {
        "species": "dog",
        "breed": "Golden Retriever",
        "photos": [LOCAL_HERO_PHOTO["dog"]] + DOG_PHOTO_POOLS["Golden Retriever"][:3],
    },
    "Luna": {
        "species": "cat",
        "breed": "Maine Coon",
        "photos": [LOCAL_HERO_PHOTO["cat"]] + CAT_PHOTO_POOLS["Maine Coon"][:3],
    },
    "Kiwi": {
        "species": "other",
        "breed": "Cockatiel",
        "photos": [LOCAL_HERO_PHOTO["other"]] + BIRD_PHOTO_POOL,
    },
}


# Per breed counter so bot heroes never collide: the i-th bot pet of a breed
# (creation order) gets pool[i % len(pool)] as its hero, then the rest of the
# pool rotated after it. Deterministic across runs.
_breed_pet_index: dict[str, int] = {}


def get_bot_photos(species: str, breed: str) -> list[str]:
    pools = DOG_PHOTO_POOLS if species == "dog" else CAT_PHOTO_POOLS
    pool = pools.get(breed, pools["Mixed" if species == "dog" else "Siamese"])
    i = _breed_pet_index.get(breed, 0)
    _breed_pet_index[breed] = i + 1
    start = i % len(pool)
    return pool[start:] + pool[:start]


def assign_bot_photos(pet) -> list[str]:
    """Fresh deterministic photos for one bot pet. Used by the warm reset
    repair pass in demo_routes when a bot hero is a /uploads URL or collides
    with an already seen hero. Same per breed rotation as the cold seed."""
    if pet.species not in ("dog", "cat"):
        return [LOCAL_HERO_PHOTO["other"]] + BIRD_PHOTO_POOL
    return get_bot_photos(pet.species, pet.breed)


def create_demo_baseline(session, sunny, luna, bot_dogs, bot_cats=None):
    """Baseline demo state for van@petsmatch.app: 10 matches each for Sunny
    and Luna plus 3 pending inbound likes for Sunny. bot_dogs must be the
    bot-owned, non aggression-flagged dogs in creation order. bot_cats, when
    given, are the bot-owned cats: Luna is a cat, so her matches come from
    the worst scoring cats when at least 10 exist, else from the dog slice.
    Only calls session.add(), so it works with a sync Session or an
    AsyncSession. Returns (sunny_matches, luna_matches, pending_targets)."""
    from app.models import Swipe, Match
    from app.matching import compute_score, haversine

    # Rank bot dogs by match score against Sunny so the baseline never drains
    # the discover stack: the BEST scorers stay unswiped (and the top 3 become
    # the pending inbound likes), while matches consume the WORST scorers,
    # which the 0.70 discover gate would hide anyway. Deterministic (id
    # tiebreaker) so warm resets rebuild the identical baseline every time.
    from app.routes.discover_routes import _pet_to_snapshot

    s_snap = _pet_to_snapshot(sunny)

    def _score_against(t_snap, pet):
        p_snap = _pet_to_snapshot(pet)
        dist = haversine(t_snap.latitude, t_snap.longitude,
                         p_snap.latitude, p_snap.longitude)
        return compute_score(t_snap, p_snap, dist)[0]

    ranked = sorted(bot_dogs, key=lambda d: (-_score_against(s_snap, d), str(d.id)))

    if len(ranked) >= 23:
        pending_targets = ranked[:3]        # best 3 -> Sunny's liked-you row
        sunny_matches = ranked[-10:]        # worst scorers become the matches
        luna_matches = ranked[-20:-10]
    else:
        # Tiny pool fallback: old creation-order slicing, nothing crashes.
        pending_targets = ranked[:3]
        sunny_matches = ranked[3:13]
        luna_matches = ranked[13:23]

    # Luna is a cat: with enough non aggressive bot cats her matches come from
    # the WORST scoring cats against her (same ranking idea as Sunny), so the
    # baseline never holds a cross species match the app could not create.
    # Databases seeded before Luna became a cat hold too few cats and keep the
    # dog slice above, where Luna is still a dog anyway.
    cats = [c for c in (bot_cats or []) if not c.aggression_flag]
    if len(cats) >= 10:
        l_snap = _pet_to_snapshot(luna)
        ranked_cats = sorted(cats, key=lambda c: (-_score_against(l_snap, c), str(c.id)))
        luna_matches = ranked_cats[-10:]

    def make_match(my_pet, bot_pet):
        # Both swipe directions (reciprocal like) ...
        session.add(Swipe(from_pet_id=my_pet.id, to_pet_id=bot_pet.id, decision="like"))
        session.add(Swipe(from_pet_id=bot_pet.id, to_pet_id=my_pet.id, decision="like"))
        # ... and the Match row (pet_a = van's pet, matching create_swipe).
        session.add(Match(
            pet_a_id=my_pet.id,
            pet_b_id=bot_pet.id,
            user_a_id=my_pet.owner_id,
            user_b_id=bot_pet.owner_id,
            status="matched",
        ))

    for bot_pet in sunny_matches:
        make_match(sunny, bot_pet)
    for bot_pet in luna_matches:
        make_match(luna, bot_pet)

    # Pending inbound likes: bot -> Sunny only (van hasn't swiped back yet).
    for bot_pet in pending_targets:
        session.add(Swipe(from_pet_id=bot_pet.id, to_pet_id=sunny.id, decision="like"))

    return sunny_matches, luna_matches, pending_targets


def main(allow_drop=None):
    from app.models import Swipe, Match, Message

    engine = create_engine(SYNC_URL)

    # RESET_DB=1 wipes everything and reseeds fresh (for testing). Otherwise skip if data exists.
    # Callers can force the drop off with allow_drop=False (the /demo/reset
    # endpoint does, so a stray RESET_DB on the server never wipes real users).
    drop = allow_drop if allow_drop is not None else os.getenv("RESET_DB") == "1"
    if drop:
        print("RESET_DB=1: dropping all tables and reseeding fresh...")
        Base.metadata.drop_all(engine)

    Base.metadata.create_all(engine)  # ensure tables exist (for SQLite)

    with Session(engine) as session:
        existing = session.query(User).first()
        if existing:
            print("Seed data already exists. Skipping.")
            return

        random.seed(42)  # reproducible

        # Extended avatar pool (20 users)
        avatars = USER_AVATARS + [
            "https://randomuser.me/api/portraits/women/33.jpg",
            "https://randomuser.me/api/portraits/men/41.jpg",
            "https://randomuser.me/api/portraits/women/77.jpg",
            "https://randomuser.me/api/portraits/men/55.jpg",
            "https://randomuser.me/api/portraits/women/21.jpg",
            "https://randomuser.me/api/portraits/men/18.jpg",
            "https://randomuser.me/api/portraits/women/91.jpg",
            "https://randomuser.me/api/portraits/men/66.jpg",
            "https://randomuser.me/api/portraits/women/42.jpg",
            "https://randomuser.me/api/portraits/men/29.jpg",
        ]

        # Create 20 users. user1 is the primary demo account (van@petsmatch.app),
        # the rest are bot accounts (bot1..bot19@petsmatch.test). All share password123.
        users: list[User] = []
        for i in range(20):
            email = "van@petsmatch.app" if i == 0 else f"bot{i}@petsmatch.test"
            u = User(
                id=uuid.uuid4(),
                email=email,
                password_hash=hash_password("password123"),
                is_verified=i < 15,
                avatar_url=avatars[i],
            )
            users.append(u)
            session.add(u)

        session.flush()
        print(f"Created {len(users)} users")

        # 41 pets: 27 dogs + 13 cats on curated 4K photos + van's bird. Order
        # matters: owner = users[i // 2], so pets[0] and pets[1] belong to
        # van@petsmatch.app. Luna is a cat so her matches can be cats too.
        pet_configs = [
            # van@petsmatch.app pets
            ("dog", "Golden Retriever", "Sunny", "m", 4, ["friendly", "playful", "curious"]),
            ("cat", "Maine Coon", "Luna", "l", 5, ["energetic", "independent", "protective"]),
            # bot1 pets
            ("dog", "Golden Retriever", "Waffles", "m", 3, ["friendly", "calm", "playful"]),
            ("dog", "Labrador Retriever", "Moose", "l", 4, ["friendly", "energetic", "protective"]),
            # bot2 pets
            ("dog", "Golden Retriever", "Honey", "m", 3, ["calm", "friendly", "curious"]),
            ("dog", "Siberian Husky", "Storm", "l", 5, ["energetic", "protective", "independent"]),
            # bot3 pets
            ("dog", "Beagle", "Ollie", "m", 4, ["playful", "curious", "friendly"]),
            ("dog", "Beagle", "Biscuit", "m", 3, ["curious", "playful", "calm"]),
            # bot4 pets
            ("dog", "Labrador Retriever", "Pepper", "m", 3, ["friendly", "calm", "playful"]),
            ("dog", "Corgi", "Pretzel", "m", 5, ["energetic", "playful", "friendly"]),
            # bot5 pets
            ("dog", "Corgi", "Nori", "m", 4, ["playful", "friendly", "curious"]),
            ("dog", "French Bulldog", "Gus", "m", 2, ["calm", "friendly"]),
            # bot6 pets
            ("dog", "French Bulldog", "Coco", "m", 2, ["calm", "curious", "friendly"]),
            ("dog", "Pug", "Mochi", "s", 2, ["calm", "playful", "friendly"]),
            # bot7 pets
            ("dog", "Shiba Inu", "Kenji", "m", 3, ["independent", "curious", "calm"]),
            ("dog", "Mixed", "Scout", "m", 4, ["playful", "energetic", "curious"]),
            # bot8 pets
            ("dog", "Mixed", "Ziggy", "m", 3, ["friendly", "playful"]),
            ("dog", "Mixed", "Rocket", "l", 5, ["energetic", "protective", "independent"]),
            # bot9 pets
            ("cat", "Siamese", "Miso", "s", 2, ["curious", "independent"]),
            ("cat", "Maine Coon", "Clover", "l", 3, ["friendly", "calm"]),
            # bot10 pets
            ("cat", "Bengal", "Juniper", "m", 4, ["playful", "energetic", "curious"]),
            ("cat", "British Shorthair", "Sable", "m", 2, ["calm", "independent"]),
            # bot11 pets
            ("dog", "Golden Retriever", "Cider", "m", 4, ["friendly", "playful", "calm"]),
            ("dog", "Labrador Retriever", "Bailey", "l", 4, ["friendly", "energetic", "curious"]),
            # bot12 pets
            ("dog", "Siberian Husky", "Blizzard", "l", 5, ["energetic", "independent", "protective"]),
            ("dog", "Beagle", "Peanut", "m", 3, ["curious", "playful", "friendly"]),
            # bot13 pets
            ("dog", "Corgi", "Waddles", "m", 5, ["playful", "friendly", "energetic"]),
            ("dog", "French Bulldog", "Tofu", "m", 2, ["calm", "friendly", "curious"]),
            # bot14 pets
            ("dog", "Pug", "Dumpling", "s", 2, ["calm", "playful", "friendly"]),
            ("dog", "Shiba Inu", "Yuki", "m", 3, ["independent", "curious", "calm"]),
            # bot15 pets (cats, so Luna's cat baseline has a big enough pool)
            ("cat", "Siamese", "Bandit", "m", 4, ["playful", "energetic", "curious"]),
            ("cat", "Maine Coon", "Clementine", "m", 3, ["friendly", "calm", "playful"]),
            # bot16 pets
            ("dog", "Golden Retriever", "Marley", "l", 4, ["friendly", "energetic", "protective"]),
            ("dog", "Labrador Retriever", "Willow", "m", 3, ["calm", "friendly", "curious"]),
            # bot17 pets (cats, so Luna's cat baseline has a big enough pool)
            ("cat", "Bengal", "Copper", "m", 4, ["playful", "curious", "energetic"]),
            ("cat", "British Shorthair", "Pumpkin", "m", 4, ["playful", "friendly", "curious"]),
            # bot18 pets
            ("cat", "Siamese", "Pixel", "s", 3, ["curious", "independent", "playful"]),
            ("cat", "Maine Coon", "Nimbus", "l", 3, ["friendly", "calm"]),
            # bot19 pets
            ("cat", "Bengal", "Saffron", "m", 4, ["playful", "energetic", "curious"]),
            ("cat", "British Shorthair", "Pebbles", "m", 2, ["calm", "independent"]),
            # van's third pet: a bird, so the app shows the realistic bird photo
            ("other", "Cockatiel", "Kiwi", "xs", 3, ["curious", "playful", "friendly"]),
        ]
        # The trailing bird belongs to van (index 0), not users[i // 2].
        VAN_BIRD_INDEX = len(pet_configs) - 1

        print("Assigning curated pet photos...")
        pets: list[Pet] = []
        for i, (species, breed, name, size, energy, tags) in enumerate(pet_configs):
            owner = users[0] if i == VAN_BIRD_INDEX else users[i // 2]

            vaccinated = i not in (7, 13)  # Biscuit, Mochi unverified
            aggressive = i == 17  # Rocket, tests the safety filter

            if species == "other":
                # Birds keep the local /uploads hero, there is no remote bird
                # breed pool. Applies to van's Kiwi and any future bot bird.
                photos = [LOCAL_HERO_PHOTO["other"]] + BIRD_PHOTO_POOL
            elif owner is users[0]:
                # Van's pets use the canonical VAN_PETS photos (local /uploads
                # hero first so cards render even when Unsplash is down),
                # shared with the warm reset repair pass in demo_routes.
                photos = list(VAN_PETS[name]["photos"])
            else:
                photos = get_bot_photos(species, breed)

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

        session.flush()
        print(f"Created {len(pets)} pets")

        # ------------------------------------------------------------------
        # Matches + pending likes for van@petsmatch.app (Sunny + Luna).
        #
        # 20 matches: Sunny matches 10 bot pets, Luna matches 10 bot pets.
        # A real Match needs BOTH swipe directions (van's pet -> bot AND
        # bot -> van's pet) plus a Match row, mirroring swipe_routes.create_swipe
        # (pet_a = the pet that swiped last, here van's pet; pet_b = the bot pet).
        #
        # Species must line up with the app's matching filter: Sunny is a dog
        # and Luna is a cat, so Sunny matches dogs and Luna matches cats.
        # ------------------------------------------------------------------
        sunny, luna = pets[0], pets[1]

        # Bot owned dogs and cats (skip Sunny/Luna themselves and Kiwi).
        # Skip Rocket (aggression_flag) so we never match into a safety-flagged pet.
        bot_dogs = [
            p for p in pets[2:]
            if p.species == "dog" and not p.aggression_flag
        ]
        bot_cats = [
            p for p in pets[2:]
            if p.species == "cat" and not p.aggression_flag
        ]

        sunny_matches, luna_matches, pending_targets = create_demo_baseline(
            session, sunny, luna, bot_dogs, bot_cats
        )

        total_matches = len(sunny_matches) + len(luna_matches)

        session.commit()
        print(f"Created {total_matches} matches "
              f"(Sunny: {len(sunny_matches)}, Luna: {len(luna_matches)}) and "
              f"{len(pending_targets)} pending inbound likes.")

        # Print summary
        print(f"\n--- Seed Data Summary ({len(users)} users, {len(pets)} pets, "
              f"{total_matches} matches, {len(pending_targets)} pending likes) ---")
        for u in users:
            owned = [p for p in pets if p.owner_id == u.id]
            pet_names = ", ".join(f"{p.name} ({p.species}/{p.size_class})" for p in owned)
            print(f"  {u.email} [verified={u.is_verified}] -> {pet_names}")

        print(f"\nLogin: van@petsmatch.app / password123")
        print(f"  van starts with {total_matches} matches. Pending likes from "
              f"{', '.join(p.name for p in pending_targets)} -> like them back in "
              f"Discover to trigger the match celebration.")
        print("Done!")


if __name__ == "__main__":
    main()
