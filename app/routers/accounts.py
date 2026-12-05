"""Discovered account endpoints (GET/PATCH/DELETE /api/v1/accounts)."""
from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import func, or_, select, desc
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.discovered_account import DiscoveredAccount
from app.models.service import Service
from app.models.user import User
from app.routers.auth import get_current_user

router = APIRouter(tags=["Accounts"], redirect_slashes=False)


class UpdateAccountRequest(BaseModel):
    accountStatus: Optional[str] = None
    cleanupStatus: Optional[str] = None
    account_status: Optional[str] = None
    cleanup_status: Optional[str] = None


class ServiceRef(BaseModel):
    id: str
    name: str
    domain: str
    category: str
    officialUrl: Optional[str] = None
    deletionUrl: Optional[str] = None
    privacyUrl: Optional[str] = None
    unsubscribeUrl: Optional[str] = None
    alternativeDomains: Optional[List[str]] = None


class AccountResponse(BaseModel):
    id: str
    serviceId: Optional[str] = None
    scanId: Optional[str] = None
    email: str
    domain: Optional[str] = None
    category: Optional[str] = None
    confidence: float
    confidenceLabel: str = "unverified"
    evidenceType: Optional[str] = None
    accountStatus: str = "unknown"
    cleanupStatus: str = "not_started"
    detectedAt: Optional[datetime] = None
    service: Optional[ServiceRef] = None


class PaginatedAccounts(BaseModel):
    items: List[AccountResponse]
    total: int
    page: int
    limit: int
    totalPages: int


def confidence_label(confidence: float) -> str:
    if confidence >= 0.9:
        return "confirmed"
    if confidence >= 0.7:
        return "likely"
    if confidence >= 0.5:
        return "possible"
    return "unverified"


def to_service_ref(service: Optional[Service]) -> Optional[ServiceRef]:
    if service is None:
        return None
    from app.routers.services import _split_domains

    return ServiceRef(
        id=str(service.id),
        name=service.name,
        domain=service.domain,
        category=service.category or "other",
        officialUrl=service.official_url,
        deletionUrl=service.deletion_url,
        privacyUrl=service.privacy_url,
        unsubscribeUrl=service.unsubscribe_url,
        alternativeDomains=_split_domains(service.alternative_domains),
    )


def to_account_response(
    account: DiscoveredAccount,
    service: Optional[ServiceRef] = None,
) -> dict:
    return {
        "id": str(account.id),
        "serviceId": str(account.service_id) if account.service_id else None,
        "scanId": str(account.scan_id) if account.scan_id else None,
        "email": account.email,
        "domain": account.domain,
        "category": account.category,
        "confidence": account.confidence or 0.0,
        "confidenceLabel": confidence_label(account.confidence or 0.0),
        "evidenceType": account.evidence_type,
        "accountStatus": account.account_status or "unknown",
        "cleanupStatus": account.cleanup_status or "not_started",
        "detectedAt": account.detected_at,
        "service": service,
    }


def get_service_ref(service_id, db: Session) -> Optional[ServiceRef]:
    if not service_id:
        return None
    service = db.execute(select(Service).where(Service.id == service_id)).scalar_one_or_none()
    return to_service_ref(service)


def load_account(account_id: str, current_user: User, db: Session) -> DiscoveredAccount:
    account = db.execute(
        select(DiscoveredAccount).where(DiscoveredAccount.id == account_id)
    ).scalar_one_or_none()
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")
    if str(account.user_id) != str(current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")
    return account


@router.get("", response_model=PaginatedAccounts)
@router.get("/", response_model=PaginatedAccounts, include_in_schema=False)
async def list_accounts(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=200),
    page_size: int = Query(None, ge=1, le=200),
    search: Optional[str] = Query(None),
    cleanup_status: Optional[str] = Query(None),
    cleanupStatus: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    scan_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List discovered accounts for the current user (paginated, camelCase)."""
    size = page_size or limit
    stmt = select(DiscoveredAccount).where(DiscoveredAccount.user_id == current_user.id)

    status_filter = cleanup_status or cleanupStatus
    if status_filter and status_filter != "all":
        stmt = stmt.where(DiscoveredAccount.cleanup_status == status_filter)
    if category and category != "all":
        stmt = stmt.where(DiscoveredAccount.category == category)
    if scan_id:
        stmt = stmt.where(DiscoveredAccount.scan_id == scan_id)
    if search:
        pattern = f"%{search.lower()}%"
        stmt = stmt.where(
            or_(
                DiscoveredAccount.email.ilike(pattern),
                DiscoveredAccount.domain.ilike(pattern),
                DiscoveredAccount.category.ilike(pattern),
            )
        )

    total = db.execute(
        select(func.count()).select_from(stmt.subquery())
    ).scalar() or 0
    rows = db.execute(
        stmt.order_by(desc(DiscoveredAccount.detected_at)).offset((page - 1) * size).limit(size)
    ).scalars().all()

    items = [
        to_account_response(account, service=get_service_ref(account.service_id, db))
        for account in rows
    ]
    return PaginatedAccounts(
        items=items,
        total=total,
        page=page,
        limit=size,
        totalPages=(total + size - 1) // size if size else 0,
    )


@router.get("/{account_id}", response_model=AccountResponse)
async def get_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = load_account(account_id, current_user, db)
    return to_account_response(account, service=get_service_ref(account.service_id, db))


@router.patch("/{account_id}", response_model=AccountResponse)
async def update_account(
    account_id: str,
    body: UpdateAccountRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = load_account(account_id, current_user, db)

    new_account_status = body.accountStatus or body.account_status
    new_cleanup_status = body.cleanupStatus or body.cleanup_status
    if new_account_status is not None:
        account.account_status = new_account_status
    if new_cleanup_status is not None:
        account.cleanup_status = new_cleanup_status

    db.commit()
    db.refresh(account)
    return to_account_response(account, service=get_service_ref(account.service_id, db))


@router.delete("/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(
    account_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    account = load_account(account_id, current_user, db)
    db.delete(account)
    db.commit()
