# P-21 · Petsgram Backend

<img src="media/images/hero-summit.png" alt="Petsgram Backend card: a server that finds safe pet play matches nearby" width="800">

**Status:** Working

## Summary

Petsgram is an app where pets meet nearby pets. This repo is its server. It finds good matches and keeps people safe.

## Why we built it

Pet owners want play dates close to home. Strangers can also be unsafe. So safety comes before any match score.

## Important points

- The safe-match rules run first. A good score never skips them.
- Blocked users never show up in your list.
- Logins use tokens. Passwords are stored as hashes.
- Each address gets 120 calls a minute at most.
- The deploy files `render.yaml`, `Dockerfile` and `start.sh` drive the live server.

## The story (STAR)

| | |
|---|---|
| **Situation** | Pet owners had no safe way to find nearby friends. |
| **Task** | Build the server for a swipe and match pet app. |
| **Action** | We built a FastAPI server with a Postgres database. |
| **Result** | 6 route files, 7 data tables, 2 database updates. |

## How to use it

1. Start your own Postgres database. This repo does not ship one.
2. Set `DATABASE_URL`, `JWT_SECRET` and `PORT=8000`. Use your own secret. Then run `pip install -r requirements.txt` and `bash start.sh`.
3. Open `http://localhost:8000/docs` to try the calls.

On start, `start.sh` runs `alembic upgrade head`. Then `seed.py` adds 10 users and 20 pets. They all live close to New York City. It skips this if data exists.

### Deploy on Render

The `render.yaml` file makes a free Postgres database. It also makes a Docker web service. Render makes `JWT_SECRET` for you. These files run the live server. Change them only on purpose.

## What the server does

- Auth (`/auth`): Sign up, log in, see your account.
- Pets (`/pets`): Add, list and edit your pets.
- Discover (`/discover`): Find nearby pets that pass the safety rules.
- Swipes (`/swipes`): Like or pass on a pet.
- Matches (`/matches`): See matches and send messages. Live chat uses `/ws/matches/{match_id}`.
- Blocks and reports (`/blocks`, `/reports`): Block or report a user.
- Health (`/health`): Says the server is up.

## What is inside

- Server code lives in `app/`.
- Each group of calls has its own file in `app/routes/`.
- Matching and ranking happen in `app/matching.py`.
- Database changes sit in `alembic/`.
- Sample pets come from `seed.py`.
- Our card picture is in `media/images/`.

## Built with

Python, FastAPI, Postgres, SQLAlchemy, Alembic, Docker, Render.

## Safety

`app/config.py` has fallback values for local tests only. Always set your own `JWT_SECRET` and database password. Keep your `.env` out of git.

## What is next

- Add tests for the matching rules.

## Rules for changes

How branches are named and how work goes into `master`: see [CONTRIBUTING.md](CONTRIBUTING.md).
