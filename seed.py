# File: backend/seed.py
"""
Seed script: creates 20 users, 41 pets around NYC (dogs, cats, birds on curated 4K photos).
Demo login: van@petsmatch.app / password123 (bots: bot1..bot19@petsmatch.test / password123).
van@petsmatch.app owns Dog + Cat + Bird, who start with baseline matches plus a few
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

# Curated 4K bird photos per breed (Unsplash CDN), same shape as the dog and
# cat pools. Every photo id below was verified to return HTTP 200 before
# landing here. No photo id is reused across any pool.
BIRD_PHOTO_POOLS = {
    "Cockatiel": [
        _u("photo-1517101724602-c257fe568157"),
        _u("photo-1444464666168-49d633b86797"),
        _u("photo-1480044965905-02098d419e96"),
    ],
    "Parakeet": [
        _u("photo-1552728089-57bdde30beb3"),
        _u("photo-1522858547137-f1dcec554f55"),
        _u("photo-1555169062-013468b47731"),
    ],
    "Macaw": [
        _u("photo-1452570053594-1b985d6ea890"),
        _u("photo-1544923408-75c5cef46f14"),
        _u("photo-1549608276-5786777e6587"),
        _u("photo-1544181093-c712fb401bdc"),
    ],
}

# Canonical name/species/breed/photos for van's three pets, keyed by their
# literal species names. The cold seed and the warm reset repair pass
# (demo_routes) both read this, and the repair pass also matches on the
# aliases so deployed rows still named Sunny/Luna/Kiwi get renamed on their
# next reset. photos[0] is the local /uploads hero so the cards render even
# when Unsplash is unreachable.
VAN_PETS = {
    "Dog": {
        "species": "dog",
        "breed": "Golden Retriever",
        "aliases": ("Sunny",),
        "photos": [LOCAL_HERO_PHOTO["dog"]] + DOG_PHOTO_POOLS["Golden Retriever"][:3],
    },
    "Cat": {
        "species": "cat",
        "breed": "Maine Coon",
        "aliases": ("Luna",),
        "photos": [LOCAL_HERO_PHOTO["cat"]] + CAT_PHOTO_POOLS["Maine Coon"][:3],
    },
    "Bird": {
        "species": "other",
        "breed": "Cockatiel",
        "aliases": ("Kiwi",),
        "photos": [LOCAL_HERO_PHOTO["other"]] + BIRD_PHOTO_POOLS["Cockatiel"][:3],
    },
}


# Per breed counter so bot heroes never collide: the i-th bot pet of a breed
# (creation order) gets pool[i % len(pool)] as its hero, then the rest of the
# pool rotated after it. Deterministic across runs.
_breed_pet_index: dict[str, int] = {}


def get_bot_photos(species: str, breed: str) -> list[str]:
    if species == "dog":
        pools, fallback = DOG_PHOTO_POOLS, "Mixed"
    elif species == "cat":
        pools, fallback = CAT_PHOTO_POOLS, "Siamese"
    else:
        pools, fallback = BIRD_PHOTO_POOLS, "Cockatiel"
    pool = pools.get(breed, pools[fallback])
    i = _breed_pet_index.get(breed, 0)
    _breed_pet_index[breed] = i + 1
    start = i % len(pool)
    return pool[start:] + pool[:start]


def assign_bot_photos(pet) -> list[str]:
    """Fresh deterministic photos for one bot pet. Used by the warm reset
    repair pass in demo_routes when a bot hero is a /uploads URL or collides
    with an already seen hero. Same per breed rotation as the cold seed."""
    return get_bot_photos(pet.species, pet.breed)


def create_demo_baseline(session, van_dog, van_cat, bot_dogs, bot_cats=None):
    """Baseline demo state for van@petsmatch.app: matches for Dog and Cat
    plus 3 pending inbound likes for Dog. bot_dogs must be the bot-owned,
    non aggression-flagged dogs in creation order. bot_cats, when given, are
    the bot-owned cats and feed Cat's baseline the same way. Matches consume
    the WORST scorers and are capped so at least 8 candidates that pass the
    real discover gate stay unswiped per pet, so the swipe stack never runs
    dry. Bird gets no baseline matches: its stack is untouched bird bots.
    Only calls session.add(), so it works with a sync Session or an
    AsyncSession. Returns (dog_matches, cat_matches, pending_targets)."""
    from app.models import Swipe, Match
    from app.matching import compute_score, discover, haversine
    from app.routes.discover_routes import _pet_to_snapshot

    def _score_against(t_snap, pet):
        p_snap = _pet_to_snapshot(pet)
        dist = haversine(t_snap.latitude, t_snap.longitude,
                         p_snap.latitude, p_snap.longitude)
        return compute_score(t_snap, p_snap, dist)[0]

    def _pick_matches(target, pool, protected=(), keep=8, cap=10):
        """Worst scorers become the matches, best stay unswiped. Capped so
        at least `keep` pets that pass the real discover gate (score, safety,
        radius) are left unswiped, so the discover stack never runs dry.
        `protected` pets are never picked (the pending likes stay swipeable).
        Deterministic (id tiebreaker) so warm resets rebuild the identical
        baseline every time."""
        t_snap = _pet_to_snapshot(target)
        gate_ids = {
            sc.pet_id
            for sc in discover(t_snap, [_pet_to_snapshot(p) for p in pool],
                               block_pairs=set(), k=max(len(pool), 1))
        }
        protected_ids = {p.id for p in protected}
        spare = max(0, len(gate_ids) - keep)
        ranked = sorted(pool, key=lambda p: (-_score_against(t_snap, p), str(p.id)))
        picked = []
        for p in reversed(ranked):
            if len(picked) >= cap:
                break
            if p.id in protected_ids:
                continue
            if p.id in gate_ids:
                # A gate-passing pet only becomes a match while more than
                # `keep` of them would still be left in the stack.
                if spare <= 0:
                    continue
                spare -= 1
            picked.append(p)
        return picked

    # Best 3 dogs -> Dog's pending liked-you row: they stay unswiped so the
    # match celebration is always one like away.
    d_snap = _pet_to_snapshot(van_dog)
    ranked_dogs = sorted(bot_dogs, key=lambda d: (-_score_against(d_snap, d), str(d.id)))
    pending_targets = ranked_dogs[:3]

    dog_matches = _pick_matches(van_dog, bot_dogs, protected=pending_targets)

    # Cat matches only when the repaired pet really is a cat and cats exist,
    # so the baseline never holds a cross species match the app could not
    # create. Cat-poor databases just get a shorter all-cat baseline.
    cats = [c for c in (bot_cats or []) if not c.aggression_flag]
    cat_matches = []
    if van_cat.species == "cat" and cats:
        cat_matches = _pick_matches(van_cat, cats)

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

    for bot_pet in dog_matches:
        make_match(van_dog, bot_pet)
    for bot_pet in cat_matches:
        make_match(van_cat, bot_pet)

    # Pending inbound likes: bot -> Dog only (van hasn't swiped back yet).
    for bot_pet in pending_targets:
        session.add(Swipe(from_pet_id=bot_pet.id, to_pet_id=van_dog.id, decision="like"))

    return dog_matches, cat_matches, pending_targets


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
        # Skip only when the demo user already exists: real users may be
        # present on a database that just had its demo rows hard-reset, and
        # they must never block the reseed.
        existing = session.query(User).filter_by(email="van@petsmatch.app").first()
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

        # 41 pets: 17 dogs + 15 cats + 9 birds on curated 4K photos. Order
        # matters: owner = users[i // 2], so pets[0] and pets[1] belong to
        # van@petsmatch.app. Every van pet gets a same species bot pool big
        # enough for a real discover stack (matching is same species only).
        pet_configs = [
            # van@petsmatch.app pets, named after their literal species
            ("dog", "Golden Retriever", "Dog", "m", 4, ["friendly", "playful", "curious"]),
            # Mainstream profile on purpose: an outlier (l/5/protective) only
            # cleared the 0.70 gate against 1 of 14 bot cats, starving the stack.
            ("cat", "Maine Coon", "Cat", "m", 4, ["friendly", "playful", "independent"]),
            # bot1 pets
            # Mirrors Dog's profile so the gate passes at its 7km jitter and
            # the discover stack holds 8, not 7.
            ("dog", "Golden Retriever", "Waffles", "m", 4, ["friendly", "playful", "curious"]),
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
            ("cat", "Maine Coon", "Clover", "m", 4, ["friendly", "playful", "independent"]),
            # bot10 pets
            ("cat", "Bengal", "Juniper", "m", 4, ["friendly", "playful", "independent"]),
            ("cat", "British Shorthair", "Sable", "m", 4, ["friendly", "playful", "independent"]),
            # bot11 pets (birds, sized xs/s so they pass safety against Bird)
            ("other", "Cockatiel", "Mango", "xs", 3, ["curious", "playful", "friendly"]),
            ("other", "Cockatiel", "Pip", "xs", 3, ["curious", "playful", "friendly"]),
            # bot12 pets (birds)
            ("other", "Cockatiel", "Skye", "s", 3, ["curious", "playful", "friendly"]),
            ("other", "Parakeet", "Pico", "xs", 3, ["curious", "playful", "friendly"]),
            # bot13 pets (birds)
            ("other", "Parakeet", "Chirp", "xs", 4, ["playful", "energetic", "curious"]),
            ("other", "Parakeet", "Kiki", "xs", 3, ["curious", "friendly", "playful"]),
            # bot14 pets (birds)
            ("other", "Macaw", "Rio", "s", 3, ["playful", "curious", "friendly"]),
            ("other", "Macaw", "Azul", "s", 4, ["energetic", "curious", "friendly"]),
            # bot15 pets (cats, so Cat's baseline has a big enough pool)
            ("cat", "Siamese", "Bandit", "m", 4, ["friendly", "playful", "independent"]),
            ("cat", "Maine Coon", "Clementine", "m", 4, ["friendly", "playful", "independent"]),
            # bot16 pets (cats, tuned toward Cat's own energy and tags)
            ("cat", "Maine Coon", "Marble", "l", 5, ["energetic", "independent", "protective"]),
            ("cat", "Bengal", "Cleo", "m", 4, ["friendly", "playful", "independent"]),
            # bot17 pets (cats, so Cat's baseline has a big enough pool)
            ("cat", "Bengal", "Copper", "m", 4, ["friendly", "playful", "independent"]),
            ("cat", "British Shorthair", "Pumpkin", "m", 4, ["friendly", "playful", "independent"]),
            # bot18 pets
            ("cat", "Siamese", "Pixel", "m", 4, ["independent", "playful", "friendly"]),
            ("cat", "Maine Coon", "Nimbus", "l", 4, ["friendly", "playful", "independent"]),
            # bot19 pets
            ("cat", "Bengal", "Saffron", "m", 4, ["friendly", "playful", "independent"]),
            ("cat", "British Shorthair", "Pebbles", "m", 4, ["friendly", "playful", "independent"]),
            # van's third pet: a bird, so the app shows the realistic bird photo
            ("other", "Cockatiel", "Bird", "xs", 3, ["curious", "playful", "friendly"]),
        ]
        # The trailing bird belongs to van (index 0), not users[i // 2].
        VAN_BIRD_INDEX = len(pet_configs) - 1

        print("Assigning curated pet photos...")
        pets: list[Pet] = []
        for i, (species, breed, name, size, energy, tags) in enumerate(pet_configs):
            owner = users[0] if i == VAN_BIRD_INDEX else users[i // 2]

            vaccinated = i not in (7, 13)  # Biscuit, Mochi unverified
            aggressive = i == 17  # Rocket, tests the safety filter

            if owner is users[0]:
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
        # Matches + pending likes for van@petsmatch.app (Dog + Cat).
        #
        # A real Match needs BOTH swipe directions (van's pet -> bot AND
        # bot -> van's pet) plus a Match row, mirroring swipe_routes.create_swipe
        # (pet_a = the pet that swiped last, here van's pet; pet_b = the bot pet).
        #
        # Species must line up with the app's matching filter: Dog matches
        # dogs and Cat matches cats. Bird starts with no matches, just a
        # full stack of bird bots in discover.
        # ------------------------------------------------------------------
        van_dog, van_cat = pets[0], pets[1]

        # Bot owned dogs and cats (skip van's own pets, pets[2:] and the
        # trailing Bird is van's too, but it is neither dog nor cat).
        # Skip Rocket (aggression_flag) so we never match into a safety-flagged pet.
        bot_dogs = [
            p for p in pets[2:]
            if p.species == "dog" and not p.aggression_flag
        ]
        bot_cats = [
            p for p in pets[2:]
            if p.species == "cat" and not p.aggression_flag
        ]

        dog_matches, cat_matches, pending_targets = create_demo_baseline(
            session, van_dog, van_cat, bot_dogs, bot_cats
        )

        total_matches = len(dog_matches) + len(cat_matches)

        session.commit()
        print(f"Created {total_matches} matches "
              f"(Dog: {len(dog_matches)}, Cat: {len(cat_matches)}) and "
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
