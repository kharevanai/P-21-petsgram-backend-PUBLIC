# File: backend/app/matching.py
"""
Hybrid Constrained Recommender — implements the paper's matching pipeline:
  Location filter (Eq 2) → Hard rules H (Eq 3) → Safety rules G (Eq 4)
  → Compatibility score (Eq 5-7) → Top-K (Eq 8)

CRITICAL INVARIANT: Stages 1-3 define eligibility.
Scoring (stage 4) NEVER overrides eligibility.
"""
from __future__ import annotations

import math
import uuid
from dataclasses import dataclass, field

from app.config import (
    ALPHA,
    DEFAULT_RADIUS_KM,
    DEFAULT_TOP_K,
    LAMBDA_DECAY,
    MIN_MATCH_SCORE,
    SIZE_CLASSES,
    TEMPERAMENT_TAGS,
)

EARTH_RADIUS_KM = 6371.0

# Size class ordinal for mismatch calculation
SIZE_ORD: dict[str, int] = {s: i for i, s in enumerate(SIZE_CLASSES)}
# Temperament tag index for binary vector
TAG_IDX: dict[str, int] = {t: i for i, t in enumerate(TEMPERAMENT_TAGS)}


# ---------------------------------------------------------------------------
# Lightweight pet snapshot used during matching (avoids ORM in hot loop)
# ---------------------------------------------------------------------------
@dataclass
class PetSnapshot:
    id: uuid.UUID
    owner_id: uuid.UUID
    species: str
    size_class: str
    energy_level: int          # 1-5
    temperament_tags: list[str]
    vaccination_verified: bool
    aggression_flag: bool
    latitude: float
    longitude: float
    owner_is_verified: bool = False


@dataclass
class ScoredCandidate:
    pet_id: uuid.UUID
    distance_km: float
    similarity: float
    distance_penalty: float
    final_score: float
    passed_hard: bool = True
    passed_safety: bool = True


# ---------------------------------------------------------------------------
# Eq 1 — Haversine distance in km
# ---------------------------------------------------------------------------
def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two points on Earth (km)."""
    rlat1, rlat2 = math.radians(lat1), math.radians(lat2)
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(rlat1) * math.cos(rlat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


# ---------------------------------------------------------------------------
# Eq 2 — Geographic candidate set C_R(pi)
# ---------------------------------------------------------------------------
def distance_filter(
    target: PetSnapshot,
    candidates: list[PetSnapshot],
    radius_km: float = DEFAULT_RADIUS_KM,
) -> list[tuple[PetSnapshot, float]]:
    """Return candidates within radius, with their distances."""
    results: list[tuple[PetSnapshot, float]] = []
    for c in candidates:
        if c.id == target.id:
            continue
        d = haversine(target.latitude, target.longitude, c.latitude, c.longitude)
        if d <= radius_km:
            results.append((c, d))
    return results


# ---------------------------------------------------------------------------
# Eq 3 — Hard feasibility H(pi, pj)
# ---------------------------------------------------------------------------
def hard_feasibility(
    target: PetSnapshot,
    candidate: PetSnapshot,
    block_pairs: set[tuple[uuid.UUID, uuid.UUID]],
) -> bool:
    """
    Returns True if candidate passes hard constraints:
    - Not same owner
    - No blocks in either direction
    - Species compatibility (dog↔dog, cat↔cat, other↔other)
    """
    # Same owner exclusion
    if target.owner_id == candidate.owner_id:
        return False

    # Block check (bidirectional)
    if (target.owner_id, candidate.owner_id) in block_pairs:
        return False
    if (candidate.owner_id, target.owner_id) in block_pairs:
        return False

    # Species compatibility
    if target.species != candidate.species:
        return False

    return True


# ---------------------------------------------------------------------------
# Eq 4 — Safety rules G(pi, pj)
# ---------------------------------------------------------------------------
def safety_rules(
    target: PetSnapshot,
    candidate: PetSnapshot,
    require_vaccination: bool = False,
    require_verified_owner: bool = False,
) -> bool:
    """
    Returns True if candidate passes safety constraints:
    - If either pet has aggression_flag → exclude
    - If vaccination required and candidate not vaccinated → exclude
    - Size mismatch >= 2 steps → exclude
    - If verified owner required and candidate owner not verified → exclude
    """
    # Aggression exclusion (either pet)
    if target.aggression_flag or candidate.aggression_flag:
        return False

    # Vaccination requirement
    if require_vaccination and not candidate.vaccination_verified:
        return False

    # Size mismatch (2+ ordinal steps)
    target_ord = SIZE_ORD.get(target.size_class, 2)
    cand_ord = SIZE_ORD.get(candidate.size_class, 2)
    if abs(target_ord - cand_ord) >= 2:
        return False

    # Verified owner requirement
    if require_verified_owner and not candidate.owner_is_verified:
        return False

    return True


# ---------------------------------------------------------------------------
# Feature vector construction
# ---------------------------------------------------------------------------
def _build_feature_vector(pet: PetSnapshot) -> list[float]:
    """
    14-dimensional feature vector:
    [0-4]  size_class one-hot (5)
    [5]    energy_level scaled to [0,1]
    [6-13] temperament tag binary (8)
    """
    vec: list[float] = [0.0] * (5 + 1 + len(TEMPERAMENT_TAGS))

    # Size one-hot
    idx = SIZE_ORD.get(pet.size_class, 2)
    vec[idx] = 1.0

    # Energy scaled
    vec[5] = (pet.energy_level - 1) / 4.0  # maps 1-5 → 0-1

    # Temperament binary
    if pet.temperament_tags:
        for tag in pet.temperament_tags:
            t_idx = TAG_IDX.get(tag.lower())
            if t_idx is not None:
                vec[6 + t_idx] = 1.0

    return vec


# ---------------------------------------------------------------------------
# Eq 5 — Weighted cosine similarity
# ---------------------------------------------------------------------------
def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity (with uniform weights for MVP)."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(x * x for x in b))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


# ---------------------------------------------------------------------------
# Eq 6 — Distance penalty
# ---------------------------------------------------------------------------
def distance_penalty(distance_km: float, lambda_: float = LAMBDA_DECAY) -> float:
    """phi(D) = exp(-lambda * D)"""
    return math.exp(-lambda_ * distance_km)


# ---------------------------------------------------------------------------
# Eq 7 — Final compatibility score
# ---------------------------------------------------------------------------
def compute_score(
    target: PetSnapshot,
    candidate: PetSnapshot,
    dist_km: float,
    alpha: float = ALPHA,
    lambda_: float = LAMBDA_DECAY,
) -> tuple[float, float, float]:
    """
    Returns (final_score, similarity, phi).
    score = alpha * sim(pi, pj) + (1 - alpha) * phi(D)
    """
    vec_i = _build_feature_vector(target)
    vec_j = _build_feature_vector(candidate)
    sim = cosine_similarity(vec_i, vec_j)
    phi = distance_penalty(dist_km, lambda_)
    score = alpha * sim + (1.0 - alpha) * phi
    return score, sim, phi


# ---------------------------------------------------------------------------
# Eq 8 — Full pipeline: discover top-K from safe set S(pi)
# ---------------------------------------------------------------------------
def discover(
    target: PetSnapshot,
    all_pets: list[PetSnapshot],
    block_pairs: set[tuple[uuid.UUID, uuid.UUID]],
    radius_km: float = DEFAULT_RADIUS_KM,
    k: int = DEFAULT_TOP_K,
    require_vaccination: bool = False,
    require_verified_owner: bool = False,
    alpha: float = ALPHA,
    lambda_: float = LAMBDA_DECAY,
    min_score: float = MIN_MATCH_SCORE,
) -> list[ScoredCandidate]:
    """
    Implements the full hybrid constrained recommender pipeline:
    1. Distance filter  → C_R(pi)
    2. Hard feasibility → C(pi)
    3. Safety rules     → S(pi)
    4. Score + rank     → Top-K
    """
    # Stage 1: distance filter
    nearby = distance_filter(target, all_pets, radius_km)

    scored: list[ScoredCandidate] = []

    for candidate, dist_km in nearby:
        # Stage 2: hard feasibility
        if not hard_feasibility(target, candidate, block_pairs):
            continue

        # Stage 3: safety rules
        if not safety_rules(target, candidate, require_vaccination, require_verified_owner):
            continue

        # Stage 4: score, then gate on the minimum match threshold
        final, sim, phi = compute_score(target, candidate, dist_km, alpha, lambda_)
        if final < min_score:
            continue
        scored.append(
            ScoredCandidate(
                pet_id=candidate.id,
                distance_km=round(dist_km, 3),
                similarity=round(sim, 4),
                distance_penalty=round(phi, 4),
                final_score=round(final, 4),
            )
        )

    # Sort descending by score, return top-K
    scored.sort(key=lambda s: s.final_score, reverse=True)
    return scored[:k]
