from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional

from app.db import get_db
from app.routers.auth import get_current_user
from app.models.user import User
from app.models.discovered_account import DiscoveredAccount
from app.models.scan import Scan
from app.models.email_sender import EmailSender
from app.models.cleanup_activity import CleanupActivity
from sqlalchemy.orm import Session
from sqlalchemy import select, func, case, desc

router = APIRouter(tags=["Dashboard"])


# ── Schemas ───────────────────────────────────────────────────────

class DashboardOverview(BaseModel):
    totalScans: int
    completedScans: int
    totalAccountsFound: int
    accountsByCleanupStatus: Dict[str, int]
    accountsByCategory: Dict[str, int]
    recentSendersCount: int
    activeCleanupActivities: int

    model_config = {"by_alias": False, "populate_by_name": True}


class ActivityEntry(BaseModel):
    id: str
    action: str
    status: str
    discoveredAccountEmail: str
    createdAt: Any

    model_config = {"from_attributes": True, "by_alias": False, "populate_by_name": True}


class ActivityResponse(BaseModel):
    items: List[ActivityEntry]
    total: int


# ── Endpoints ─────────────────────────────────────────────────────

@router.get("/overview", response_model=DashboardOverview)
async def get_overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aggregate dashboard overview for the authenticated user."""
    total_scans = db.execute(
        select(func.count(Scan.id)).where(Scan.user_id == current_user.id)
    ).scalar() or 0

    completed_scans = db.execute(
        select(func.count(Scan.id)).where(
            Scan.user_id == current_user.id, Scan.status == "completed"
        )
    ).scalar() or 0

    total_accounts = db.execute(
        select(func.count(DiscoveredAccount.id)).where(
            DiscoveredAccount.user_id == current_user.id
        )
    ).scalar() or 0

    # Cleanup status breakdown
    cleanup_stats = db.execute(
        select(
            DiscoveredAccount.cleanup_status,
            func.count(DiscoveredAccount.id).label("cnt"),
        )
        .where(DiscoveredAccount.user_id == current_user.id)
        .group_by(DiscoveredAccount.cleanup_status)
    ).all()
    by_cleanup = {row[0]: row[1] for row in cleanup_stats} if cleanup_stats else {}

    # Category breakdown
    cat_stats = db.execute(
        select(
            DiscoveredAccount.category,
            func.count(DiscoveredAccount.id).label("cnt"),
        )
        .where(DiscoveredAccount.user_id == current_user.id)
        .group_by(DiscoveredAccount.category)
    ).all()
    by_cat = {row[0] or "unknown": row[1] for row in cat_stats} if cat_stats else {}

    # Recent senders (last 30 days approx)
    recent_senders = db.execute(
        select(func.count(EmailSender.id)).where(
            EmailSender.user_id == current_user.id
        )
    ).scalar() or 0

    # Active cleanup activities
    active_cleanups = db.execute(
        select(func.count(CleanupActivity.id)).where(
            CleanupActivity.user_id == current_user.id,
            CleanupActivity.status.in_(["pending", "in_progress"]),
        )
    ).scalar() or 0

    return DashboardOverview(
        totalScans=total_scans,
        completedScans=completed_scans,
        totalAccountsFound=total_accounts,
        accountsByCleanupStatus=by_cleanup,
        accountsByCategory=by_cat,
        recentSendersCount=recent_senders,
        activeCleanupActivities=active_cleanups,
    )


@router.get("/activity", response_model=ActivityResponse)
async def get_activity(
    page: int = 1,
    page_size: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return recent cleanup activity entries for the user."""
    stmt = (
        select(
            CleanupActivity.id,
            CleanupActivity.action,
            CleanupActivity.status,
            CleanupActivity.created_at,
            DiscoveredAccount.email.label("account_email"),
        )
        .join(DiscoveredAccount, CleanupActivity.discovered_account_id == DiscoveredAccount.id)
        .where(CleanupActivity.user_id == current_user.id)
        .order_by(CleanupActivity.created_at.desc())
    )

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar() or 0
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    rows = db.execute(stmt).all()

    items = [
        ActivityEntry(
            id=str(r.id),
            action=r.action,
            status=r.status,
            discoveredAccountEmail=r.account_email,
            createdAt=r.created_at,
        )
        for r in rows
    ]

    return ActivityResponse(items=items, total=total)


# ── Frontend-Compatible Endpoints ───────────────────────────────────────

class DashboardStats(BaseModel):
    """Stats format expected by frontend (camelCase)."""
    totalAccounts: int
    totalSenders: int
    pendingCleanup: int
    confidenceBreakdown: Dict[str, int]
    recentActivity: List[Dict[str, Any]]


class RecentActivityItem(BaseModel):
    type: str
    description: str
    timestamp: str


@router.get("/stats", response_model=DashboardStats)
async def get_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get dashboard stats in camelCase format for frontend compatibility."""
    # Total discovered accounts
    total_accounts = db.execute(
        select(func.count(DiscoveredAccount.id)).where(
            DiscoveredAccount.user_id == current_user.id
        )
    ).scalar() or 0

    # Total email senders
    total_senders = db.execute(
        select(func.count(EmailSender.id)).where(
            EmailSender.user_id == current_user.id
        )
    ).scalar() or 0

    # Pending cleanup count (accounts not_started or in_progress)
    pending_cleanup = db.execute(
        select(func.count(DiscoveredAccount.id)).where(
            DiscoveredAccount.user_id == current_user.id,
            DiscoveredAccount.cleanup_status.in_(["not_started", "in_progress"])
        )
    ).scalar() or 0

    # Confidence breakdown - calculate from confidence scores
    all_accounts = db.execute(
        select(DiscoveredAccount.confidence)
        .where(DiscoveredAccount.user_id == current_user.id)
    ).scalars().all()

    def get_confidence_label(confidence: float) -> str:
        if confidence >= 0.9:
            return "confirmed"
        elif confidence >= 0.7:
            return "likely"
        elif confidence >= 0.5:
            return "possible"
        return "unverified"

    confidence_breakdown = {
        "confirmed": 0,
        "likely": 0,
        "possible": 0,
        "unverified": 0
    }
    for conf in all_accounts:
        label = get_confidence_label(conf)
        confidence_breakdown[label] = confidence_breakdown.get(label, 0) + 1

    # Recent activity - get last 10 cleanup activities
    recent_activities = db.execute(
        select(
            CleanupActivity.id,
            CleanupActivity.action,
            CleanupActivity.status,
            CleanupActivity.created_at,
            DiscoveredAccount.email.label("account_email")
        )
        .join(DiscoveredAccount, CleanupActivity.discovered_account_id == DiscoveredAccount.id)
        .where(CleanupActivity.user_id == current_user.id)
        .order_by(desc(CleanupActivity.created_at))
        .limit(10)
    ).all()

    activity_list = []
    for r in recent_activities:
        activity_list.append({
            "type": "cleanup",
            "description": f"{r.action} for {r.account_email}",
            "timestamp": r.created_at.isoformat() if hasattr(r.created_at, 'isoformat') else str(r.created_at)
        })

    return DashboardStats(
        totalAccounts=total_accounts,
        totalSenders=total_senders,
        pendingCleanup=pending_cleanup,
        confidenceBreakdown=confidence_breakdown,
        recentActivity=activity_list
    )


@router.get("/recent-activity", response_model=List[RecentActivityItem])
async def get_recent_activity(
    limit: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get recent activity in frontend-compatible format."""
    recent_activities = db.execute(
        select(
            CleanupActivity.id,
            CleanupActivity.action,
            CleanupActivity.status,
            CleanupActivity.created_at,
            DiscoveredAccount.email.label("account_email")
        )
        .join(DiscoveredAccount, CleanupActivity.discovered_account_id == DiscoveredAccount.id)
        .where(CleanupActivity.user_id == current_user.id)
        .order_by(desc(CleanupActivity.created_at))
        .limit(limit)
    ).all()

    activity_list = []
    for r in recent_activities:
        activity_list.append({
            "type": "cleanup",
            "description": f"{r.action} for {r.account_email}",
            "timestamp": r.created_at.isoformat() if hasattr(r.created_at, 'isoformat') else str(r.created_at)
        })

    return activity_list
