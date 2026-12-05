"""Cleanup activity endpoints (/api/v1/cleanup/activities)."""
import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.cleanup_activity import CleanupActivity
from app.models.discovered_account import DiscoveredAccount
from app.models.user import User
from app.routers.auth import get_current_user

router = APIRouter(tags=["Cleanup Activities"], redirect_slashes=False)

VALID_ACTIONS = {
    "request_deletion", "unsubscribe", "download_data",
    "disable_ad_personalization", "manual_review", "mark_as_ignored",
    "contact_support",
}

# The frontend uses "not_started"; the model historically used "pending".
STATUS_ALIASES = {"pending": "not_started", "not_started": "not_started"}
ALLOWED_STATUSES = {"not_started", "pending", "in_progress", "completed", "failed", "skipped"}


class CreateCleanupRequest(BaseModel):
    discoveredAccountId: Optional[str] = None
    discovered_account_id: Optional[str] = None
    action: str
    notes: Optional[str] = None
    status: Optional[str] = None


class UpdateCleanupRequest(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None


class CleanupActivityResponse(BaseModel):
    id: str
    discoveredAccountId: str
    action: str
    status: str
    notes: Optional[str] = None
    createdAt: Optional[datetime] = None
    updatedAt: Optional[datetime] = None


class PaginatedActivities(BaseModel):
    items: List[CleanupActivityResponse]
    total: int
    page: int
    limit: int
    totalPages: int


def to_response(activity: CleanupActivity) -> dict:
    return {
        "id": str(activity.id),
        "discoveredAccountId": str(activity.discovered_account_id),
        "action": activity.action,
        "status": STATUS_ALIASES.get(activity.status, activity.status),
        "notes": activity.notes,
        "createdAt": activity.created_at,
        "updatedAt": activity.updated_at,
    }


def parse_uuid(value: Optional[str], field: str):
    try:
        return uuid.UUID(str(value))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Invalid {field}")


def load_activity(activity_id: str, current_user: User, db: Session) -> CleanupActivity:
    activity = db.execute(
        select(CleanupActivity).where(
            CleanupActivity.id == parse_uuid(activity_id, "activity id")
        )
    ).scalar_one_or_none()
    if activity is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity not found")
    if str(activity.user_id) != str(current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return activity


@router.get("", response_model=PaginatedActivities)
@router.get("/", response_model=PaginatedActivities, include_in_schema=False)
@router.get("/activities", response_model=PaginatedActivities, include_in_schema=False)
async def list_activities(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=200),
    page_size: int = Query(None, ge=1, le=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    action_filter: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List cleanup activities for the current user."""
    size = page_size or limit
    stmt = select(CleanupActivity).where(CleanupActivity.user_id == current_user.id)
    if status_filter and status_filter != "all":
        stmt = stmt.where(CleanupActivity.status == status_filter)
    if action_filter and action_filter != "all":
        stmt = stmt.where(CleanupActivity.action == action_filter)
    stmt = stmt.order_by(desc(CleanupActivity.created_at))

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar() or 0
    activities = db.execute(stmt.offset((page - 1) * size).limit(size)).scalars().all()

    return PaginatedActivities(
        items=[to_response(a) for a in activities],
        total=total,
        page=page,
        limit=size,
        totalPages=(total + size - 1) // size if size else 0,
    )


@router.post("", response_model=CleanupActivityResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=CleanupActivityResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
@router.post("/activities", response_model=CleanupActivityResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_activity(
    body: CreateCleanupRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Log a cleanup action against a discovered account."""
    account_id = body.discoveredAccountId or body.discovered_account_id
    if not account_id:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="discoveredAccountId is required",
        )
    if body.action not in VALID_ACTIONS:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unknown action")

    account = db.execute(
        select(DiscoveredAccount).where(
            DiscoveredAccount.id == parse_uuid(account_id, "discoveredAccountId"),
            DiscoveredAccount.user_id == current_user.id,
        )
    ).scalar_one_or_none()
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Discovered account not found")

    initial = body.status or "not_started"
    activity = CleanupActivity(
        user_id=current_user.id,
        discovered_account_id=account.id,
        action=body.action,
        status=initial if initial in ALLOWED_STATUSES else "not_started",
        notes=body.notes,
    )
    db.add(activity)
    db.commit()
    db.refresh(activity)

    account.cleanup_status = activity.status
    db.commit()

    return CleanupActivityResponse(**to_response(activity))


@router.get("/activities/{activity_id}", response_model=CleanupActivityResponse)
@router.get("/{activity_id}", response_model=CleanupActivityResponse, include_in_schema=False)
async def get_activity(
    activity_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    activity = load_activity(activity_id, current_user, db)
    return CleanupActivityResponse(**to_response(activity))


@router.patch("/activities/{activity_id}", response_model=CleanupActivityResponse)
@router.patch("/{activity_id}", response_model=CleanupActivityResponse, include_in_schema=False)
async def update_activity(
    activity_id: str,
    body: UpdateCleanupRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    activity = load_activity(activity_id, current_user, db)

    if body.status is not None:
        if body.status not in ALLOWED_STATUSES:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unknown status")
        activity.status = body.status
        activity.updated_at = datetime.utcnow()
    if body.notes is not None:
        activity.notes = body.notes
        activity.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(activity)

    account = db.execute(
        select(DiscoveredAccount).where(DiscoveredAccount.id == activity.discovered_account_id)
    ).scalar_one_or_none()
    if account is not None:
        account.cleanup_status = STATUS_ALIASES.get(activity.status, activity.status)
        db.commit()

    return CleanupActivityResponse(**to_response(activity))


@router.delete("/activities/{activity_id}", status_code=status.HTTP_204_NO_CONTENT)
@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT, include_in_schema=False)
async def delete_activity(
    activity_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    activity = load_activity(activity_id, current_user, db)
    db.delete(activity)
    db.commit()
