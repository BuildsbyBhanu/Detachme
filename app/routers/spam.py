"""Spam / sender intelligence endpoints (/api/v1/spam)."""
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.email_sender import EmailSender
from app.models.user import User
from app.routers.auth import get_current_user

router = APIRouter(tags=["Spam / Senders"], redirect_slashes=False)


class SenderResponse(BaseModel):
    id: str
    senderEmail: str
    senderDomain: Optional[str] = None
    displayName: Optional[str] = None
    category: Optional[str] = None
    classificationConfidence: float = 0.0
    firstDetectedAt: Optional[datetime] = None
    lastDetectedAt: Optional[datetime] = None
    messageCount: int = 0
    scanId: Optional[str] = None


class PaginatedSenders(BaseModel):
    items: List[SenderResponse]
    total: int
    page: int
    limit: int
    totalPages: int


class CategoryBreakdown(BaseModel):
    category: str
    count: int
    percentage: float


class SpamTrend(BaseModel):
    month: str
    senders: int


class SenderOverview(BaseModel):
    total_senders: int
    by_category: Dict[str, int]
    top_domains: List[dict]


def to_response(sender: EmailSender) -> dict:
    return {
        "id": str(sender.id),
        "senderEmail": sender.sender_email,
        "senderDomain": sender.sender_domain,
        "displayName": sender.display_name,
        "category": sender.category,
        "classificationConfidence": sender.classification_confidence or 0.0,
        "firstDetectedAt": sender.first_detected_at,
        "lastDetectedAt": sender.last_detected_at,
        "messageCount": sender.message_count or 0,
        "scanId": str(sender.scan_id) if sender.scan_id else None,
    }


def base_query(current_user: User, category: Optional[str] = None, search: Optional[str] = None):
    stmt = select(EmailSender).where(EmailSender.user_id == current_user.id)
    if category and category != "all":
        stmt = stmt.where(EmailSender.category == category)
    if search:
        pattern = f"%{search.lower()}%"
        stmt = stmt.where(
            or_(
                EmailSender.sender_email.ilike(pattern),
                EmailSender.sender_domain.ilike(pattern),
                EmailSender.display_name.ilike(pattern),
            )
        )
    return stmt


@router.get("/senders", response_model=PaginatedSenders)
async def list_senders(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=200),
    page_size: int = Query(None, ge=1, le=200),
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List email senders detected for the current user."""
    size = page_size or limit
    stmt = base_query(current_user, category, search).order_by(desc(EmailSender.message_count))

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar() or 0
    senders = db.execute(stmt.offset((page - 1) * size).limit(size)).scalars().all()

    return PaginatedSenders(
        items=[to_response(s) for s in senders],
        total=total,
        page=page,
        limit=size,
        totalPages=(total + size - 1) // size if size else 0,
    )


@router.get("/categories", response_model=List[CategoryBreakdown])
async def get_categories(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Sender counts per category, with percentage of the whole."""
    rows = db.execute(
        select(EmailSender.category, func.count(EmailSender.id))
        .where(EmailSender.user_id == current_user.id)
        .group_by(EmailSender.category)
        .order_by(desc(func.count(EmailSender.id)))
    ).all()

    total = sum(row[1] for row in rows) or 0
    breakdown = []
    for row in rows:
        count = row[1]
        breakdown.append(
            CategoryBreakdown(
                category=row[0] or "other",
                count=count,
                percentage=round((count / total) * 100, 1) if total else 0.0,
            )
        )
    return breakdown


@router.get("/trends", response_model=List[SpamTrend])
async def get_trends(
    months: int = Query(6, ge=1, le=36),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Sender counts grouped by month for the last N months."""
    senders = db.execute(
        select(EmailSender.first_detected_at).where(EmailSender.user_id == current_user.id)
    ).scalars().all()

    now = datetime.utcnow()
    buckets: List[str] = []
    for offset in range(months - 1, -1, -1):
        total_months = now.year * 12 + (now.month - 1) - offset
        buckets.append(f"{total_months // 12:04d}-{total_months % 12 + 1:02d}")

    counts = {bucket: 0 for bucket in buckets}
    for detected in senders:
        if detected is None:
            continue
        key = detected.strftime("%Y-%m")
        if key in counts:
            counts[key] += 1

    return [SpamTrend(month=bucket, senders=counts[bucket]) for bucket in buckets]


@router.get("/top-senders", response_model=List[SenderResponse])
async def get_top_senders(
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """The highest-volume senders for the current user."""
    senders = db.execute(
        base_query(current_user)
        .order_by(desc(EmailSender.message_count))
        .limit(limit)
    ).scalars().all()
    return [to_response(s) for s in senders]


@router.get("/senders/{sender_id}", response_model=SenderResponse)
async def get_sender_detail(
    sender_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Detailed info about a specific sender."""
    sender = db.execute(
        select(EmailSender).where(
            EmailSender.id == sender_id,
            EmailSender.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if sender is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sender not found")
    return SenderResponse(**to_response(sender))


@router.get("/overview", response_model=SenderOverview)
async def get_sender_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aggregate overview of all senders for the current user."""
    senders = db.execute(
        select(EmailSender).where(EmailSender.user_id == current_user.id)
    ).scalars().all()

    by_category: Dict[str, int] = {}
    domain_counts: Dict[str, int] = {}
    for sender in senders:
        cat = sender.category or "other"
        by_category[cat] = by_category.get(cat, 0) + 1
        dom = sender.sender_domain or "unknown"
        domain_counts[dom] = domain_counts.get(dom, 0) + 1

    top_domains = sorted(
        ({"domain": d, "count": c} for d, c in domain_counts.items()),
        key=lambda item: item["count"],
        reverse=True,
    )[:10]

    return SenderOverview(total_senders=len(senders), by_category=by_category, top_domains=top_domains)
