# File: backend/app/routes/match_routes.py
from __future__ import annotations

import json
import uuid
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, status
from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.auth import decode_token, get_current_user
from app.db import get_db
from app.models import Match, Message, User
from app.schemas import MatchOut, MessageCreate, MessageOut

router = APIRouter(tags=["matches"])

# Simple in-memory WS connection store (MVP; production would use Redis pub/sub)
_ws_connections: dict[uuid.UUID, list[WebSocket]] = defaultdict(list)


# ---------------------------------------------------------------------------
# REST endpoints
# ---------------------------------------------------------------------------
@router.get("/matches", response_model=list[MatchOut])
async def list_matches(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.execute(
        select(Match)
        .options(joinedload(Match.pet_a), joinedload(Match.pet_b))
        .where(
            or_(
                Match.user_a_id == current_user.id,
                Match.user_b_id == current_user.id,
            )
        )
        .order_by(Match.created_at.desc())
    )
    return result.unique().scalars().all()


@router.get("/matches/{match_id}/messages", response_model=list[MessageOut])
async def get_messages(
    match_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Verify user is part of this match
    m = await db.execute(select(Match).where(Match.id == match_id))
    match = m.scalar_one_or_none()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if current_user.id not in (match.user_a_id, match.user_b_id):
        raise HTTPException(status_code=403, detail="Not your match")

    result = await db.execute(
        select(Message)
        .where(Message.match_id == match_id)
        .order_by(Message.created_at.asc())
    )
    return result.scalars().all()


@router.post(
    "/matches/{match_id}/messages",
    response_model=MessageOut,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    match_id: uuid.UUID,
    body: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    m = await db.execute(select(Match).where(Match.id == match_id))
    match = m.scalar_one_or_none()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")
    if current_user.id not in (match.user_a_id, match.user_b_id):
        raise HTTPException(status_code=403, detail="Not your match")

    msg = Message(
        match_id=match_id,
        sender_user_id=current_user.id,
        body=body.body,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    # Broadcast to WS connections
    msg_data = MessageOut.model_validate(msg).model_dump(mode="json")
    for ws in _ws_connections.get(match_id, []):
        try:
            await ws.send_json(msg_data)
        except Exception:
            pass

    return msg


# ---------------------------------------------------------------------------
# WebSocket for realtime chat
# ---------------------------------------------------------------------------
@router.websocket("/ws/matches/{match_id}")
async def websocket_chat(websocket: WebSocket, match_id: uuid.UUID):
    # Authenticate via query param token
    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=4001)
        return

    try:
        user_id = decode_token(token)
    except Exception:
        await websocket.close(code=4001)
        return

    await websocket.accept()
    _ws_connections[match_id].append(websocket)

    try:
        while True:
            data = await websocket.receive_text()
            # Client can send messages via WS too
            parsed = json.loads(data)
            body = parsed.get("body", "")
            if not body:
                continue

            # Persist
            async with get_db().__class__(bind=None) as _:
                pass  # For MVP, WS messages are sent via REST; WS is receive-only broadcast
    except WebSocketDisconnect:
        pass
    finally:
        _ws_connections[match_id] = [
            ws for ws in _ws_connections[match_id] if ws != websocket
        ]
