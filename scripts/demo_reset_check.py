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

    print(f"PASS (counts={second}, reset took {elapsed:.2f}s)")


if __name__ == "__main__":
    main()
