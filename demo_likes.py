#!/usr/bin/env python3
"""
Demo helper: clears swipe state, then makes every discoverable candidate
LIKE your pets first. After this, your next "like" on any card is an instant
mutual match, so the match flow is testable without a second real user.

Run with the server up:  python3 demo_likes.py
"""
import json
import sqlite3
import urllib.request
import uuid
from datetime import datetime, timezone

BASE = "http://127.0.0.1:8000"
EMAIL, PASSWORD = "van@petsmatch.app", "password123"
DB = "petsmatch.db"


def call(path, token=None, body=None):
    req = urllib.request.Request(BASE + path, method="POST" if body else "GET")
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    data = json.dumps(body).encode() if body else None
    with urllib.request.urlopen(req, data) as r:
        return json.load(r)


def main():
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # Fresh slate: matches/messages depend on swipes, so all three go together.
    cur.execute("delete from messages")
    cur.execute("delete from matches")
    cur.execute("delete from swipes")
    con.commit()
    print("cleared swipes, matches, messages")

    token = call("/auth/login", body={"email": EMAIL, "password": PASSWORD})["access_token"]
    now = datetime.now(timezone.utc).isoformat(sep=" ")
    total = 0

    for pet in call("/pets/me", token):
        deck = call(
            f"/discover?pet_id={pet['id']}&radius_km=15.0&k=20"
            "&require_vaccination=false&require_verified_owner=false",
            token,
        )
        for r in deck:
            # Inbound like: candidate -> my pet. Mutual fires on my next swipe.
            cur.execute(
                "insert into swipes (id, from_pet_id, to_pet_id, decision, created_at)"
                " values (?,?,?,'like',?)",
                (str(uuid.uuid4()), r["pet"]["id"], pet["id"], now),
            )
            total += 1
        print(f"  {pet['name']:6} <- {len(deck)} inbound likes")

    con.commit()

    # Self-check: every inbound like must still leave the deck swipeable,
    # i.e. none of them were written in the wrong direction.
    wrong = cur.execute(
        "select count(*) from swipes s join pets p on s.from_pet_id = p.id"
        " join users u on p.owner_id = u.id where u.email = ?", (EMAIL,)
    ).fetchone()[0]
    assert wrong == 0, f"{wrong} likes written FROM your own pets (wrong direction)"
    print(f"seeded {total} inbound likes, self-check passed")
    con.close()


if __name__ == "__main__":
    main()
