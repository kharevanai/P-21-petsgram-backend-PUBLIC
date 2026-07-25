#!/usr/bin/env python3
"""Check script for POST /demo/reset. Stdlib only.

Usage: DEMO_RESET_SECRET=... python scripts/demo_reset_check.py [base_url]
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
SECRET = os.environ.get("DEMO_RESET_SECRET")
COUNT_KEYS = ["users", "pets", "swipes", "matches", "messages"]


def call(method, path, headers=None, body=None):
    """Return (status_code, parsed_json_or_None). Never raises on HTTP errors."""
    req = urllib.request.Request(BASE + path, method=method)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, data, timeout=60) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        try:
            payload = json.loads(e.read().decode())
        except Exception:
            payload = None
        return e.code, payload


def fail(msg):
    print("FAIL: " + msg)
    sys.exit(1)


def reset(secret):
    headers = {"X-Demo-Secret": secret} if secret is not None else {}
    return call("POST", "/demo/reset", headers)


def main():
    if not SECRET:
        fail("DEMO_RESET_SECRET not set in environment")

    # 1. first reset
    status, body = reset(SECRET)
    if status != 200:
        fail(f"first reset: expected 200, got {status} body={body}")
    if not body or body.get("status") != "ok":
        fail(f"first reset: expected status ok, got {body}")
    for k in COUNT_KEYS:
        if not isinstance(body.get(k), int):
            fail(f"first reset: missing or non-int count '{k}' in {body}")
    first = {k: body[k] for k in COUNT_KEYS}

    # 2. register a throwaway real user (must not match the demo identity rule)
    email = f"fieldcheck+{os.getpid()}@example.com"
    password = "fieldcheck-pw-123"
    status, body = call("POST", "/auth/register", body={"email": email, "password": password})
    if status != 201 or not body or not body.get("access_token"):
        fail(f"register: expected 201 with access_token, got {status} body={body}")

    # 3. second reset: counts identical except users may be exactly one higher
    t0 = time.monotonic()
    status, body = reset(SECRET)
    elapsed = time.monotonic() - t0
    if status != 200 or not body or body.get("status") != "ok":
        fail(f"second reset: expected 200 ok, got {status} body={body}")
    second = {k: body.get(k) for k in COUNT_KEYS}
    for k in COUNT_KEYS:
        expected = first[k] + 1 if k == "users" else first[k]
        if second[k] != expected:
            fail(f"second reset: {k} expected {expected}, got {second[k]} (first={first}, second={second})")

    # 4. throwaway real user must survive and still log in
    status, body = call("POST", "/auth/login", body={"email": email, "password": password})
    if status != 200 or not body or not body.get("access_token"):
        fail(f"login after reset: real user {email} did not survive, got {status} body={body}")

    # 5. wrong secret and missing header both rejected with 403
    status, body = reset("wrong-secret")
    if status != 403:
        fail(f"wrong secret: expected 403, got {status} body={body}")
    status, body = reset(None)
    if status != 403:
        fail(f"missing header: expected 403, got {status} body={body}")

    # 6. reset must be fast (Render cold starts excluded, we timed the second call)
    if elapsed >= 2.0:
        fail(f"second reset took {elapsed:.2f}s, must be under 2s")

    # 7. van's demo pets: exactly one per species, each with its hero photo
    status, body = call(
        "POST", "/auth/login",
        body={"email": "van@petsmatch.app", "password": "password123"},
    )
    if status != 200 or not body or not body.get("access_token"):
        fail(f"van login: expected 200 with access_token, got {status} body={body}")
    auth = {"Authorization": "Bearer " + body["access_token"]}

    status, pets = call("GET", "/pets/me", auth)
    if status != 200 or not isinstance(pets, list):
        fail(f"/pets/me: expected 200 with list, got {status} body={pets}")
    hero_files = {"dog": "dog_golden", "cat": "cat_tabby", "other": "bird_cockatiel"}
    for species, fragment in hero_files.items():
        group = [p for p in pets if p.get("species") == species]
        if len(group) != 1:
            names = [(p.get("name"), p.get("species")) for p in pets]
            fail(f"van pets: expected exactly one {species}, got {len(group)} in {names}")
        photos = group[0].get("photos") or []
        hero = photos[0] if photos else ""
        if fragment not in hero:
            fail(f"van {species} hero: expected '{fragment}' in first photo, got {hero!r}")
        if not (hero.startswith("https://") or hero.startswith("http://127.0.0.1")):
            fail(f"van {species} hero: unexpected URL scheme in {hero!r}")

    # 8. discover for Sunny: full stack, every hero photo distinct
    sunny = next((p for p in pets if p.get("name") == "Sunny"), None)
    if not sunny:
        fail(f"van pets: Sunny not found in {[p.get('name') for p in pets]}")
    status, results = call("GET", f"/discover?pet_id={sunny['id']}", auth)
    if status != 200 or not isinstance(results, list):
        fail(f"/discover: expected 200 with list, got {status} body={results}")
    if len(results) < 8:
        fail(f"/discover: expected at least 8 results, got {len(results)}")
    heroes = []
    for r in results:
        photos = (r.get("pet") or {}).get("photos") or []
        hero = photos[0] if photos else ""
        if not (hero.startswith("https://") or hero.startswith("http://127.0.0.1")):
            name = (r.get("pet") or {}).get("name")
            fail(f"/discover: bad hero URL {hero!r} on pet {name}")
        heroes.append(hero)
    if len(set(heroes)) != len(heroes):
        dupes = sorted({h for h in heroes if heroes.count(h) > 1})
        fail(f"/discover: duplicate hero photos across results: {dupes}")

    print(f"PASS (counts={second}, reset took {elapsed:.2f}s)")


if __name__ == "__main__":
    main()
