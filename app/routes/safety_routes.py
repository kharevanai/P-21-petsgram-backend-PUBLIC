# File: backend/app/routes/safety_routes.py
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import get_current_user
from app.db import get_db
from app.models import Block, Report, User
from app.schemas import BlockCreate, BlockOut, ReportCreate, ReportOut

router = APIRouter(tags=["safety"])


@router.post("/blocks", response_model=BlockOut, status_code=status.HTTP_201_CREATED)
async def create_block(
    body: BlockCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if body.blocked_user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot block yourself")

    # Check duplicate
    existing = await db.execute(
        select(Block).where(
            and_(
                Block.blocker_user_id == current_user.id,
                Block.blocked_user_id == body.blocked_user_id,
            )
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Already blocked")

    block = Block(
        blocker_user_id=current_user.id,
        blocked_user_id=body.blocked_user_id,
    )
    db.add(block)
    await db.commit()
    await db.refresh(block)
    return block


@router.post("/reports", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
async def create_report(
    body: ReportCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if body.reported_user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot report yourself")

    report = Report(
        reporter_user_id=current_user.id,
        reported_user_id=body.reported_user_id,
        reason=body.reason,
        details=body.details,
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    return report
