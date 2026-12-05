"""Scan endpoints (/api/v1/scans)."""
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.discovered_account import DiscoveredAccount
from app.models.email_sender import EmailSender
from app.models.scan import Scan, ScanStatus
from app.models.user import User
from app.routers.accounts import get_service_ref, to_account_response
from app.routers.auth import get_current_user
from app.services.scan_pipeline import run_scan

router = APIRouter(tags=["Scans"], redirect_slashes=False)

SPAM_LIKE_CATEGORIES = {
    "spam", "promotion", "promotions", "marketing", "suspicious",
    "scam", "loan_ad", "loan_ads", "job_offers", "marketing/spam",
}


def confidence_label(confidence: float) -> str:
    if confidence >= 0.9:
        return "confirmed"
    if confidence >= 0.7:
        return "likely"
    if confidence >= 0.5:
        return "possible"
    return "unverified"


def calculate_scan_results(scan_id, db: Session) -> Dict[str, Any]:
    """Counts plus a short recommendation list, in frontend camelCase shape."""
    total_accounts = db.execute(
        select(func.count(DiscoveredAccount.id)).where(DiscoveredAccount.scan_id == scan_id)
    ).scalar() or 0

    email_senders = db.execute(
        select(func.count(EmailSender.id)).where(EmailSender.scan_id == scan_id)
    ).scalar() or 0

    services = db.execute(
        select(func.count(func.distinct(DiscoveredAccount.service_id))).where(
            DiscoveredAccount.scan_id == scan_id,
            DiscoveredAccount.service_id != None,  # noqa: E711
        )
    ).scalar() or 0

    return {
        "totalAccounts": total_accounts + email_senders,
        "discoveredAccounts": total_accounts,
        "emailSenders": email_senders,
        "servicesFound": services,
        "recommendations": [
            "Review discovered accounts for accuracy",
            "Prioritize high-confidence cleanup actions",
            "Unsubscribe from low-value marketing senders",
        ],
    }


class CreateScanRequest(BaseModel):
    scanType: str = Field(default="full_scan")
    scan_type: Optional[str] = None


class ScanResults(BaseModel):
    totalAccounts: int = 0
    discoveredAccounts: int = 0
    emailSenders: int = 0
    servicesFound: int = 0
    recommendations: List[str] = []
    # Real execution progress (populated by the scan pipeline while running)
    progress: Optional[int] = None
    phase: Optional[str] = None
    processedMessages: Optional[int] = None
    totalMessages: Optional[int] = None


class ScanResponse(BaseModel):
    id: str
    userId: Optional[str] = None
    scanType: str
    status: str
    startedAt: Optional[datetime] = None
    completedAt: Optional[datetime] = None
    errorMessage: Optional[str] = None
    results: ScanResults


class ScanSummary(ScanResponse):
    accountCount: int = 0
    senderCount: int = 0


class PaginatedScans(BaseModel):
    items: List[ScanSummary]
    total: int
    page: int
    limit: int
    totalPages: int


class EmailSenderResponse(BaseModel):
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


def require_scan_owner(scan_id: str, current_user: User, db: Session) -> Scan:
    """Return the user's scan, or 404. Malformed ids are treated as not found."""
    try:
        parsed = uuid.UUID(str(scan_id))
    except (ValueError, AttributeError, TypeError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found")

    scan = db.execute(
        select(Scan).where(Scan.id == parsed, Scan.user_id == current_user.id)
    ).scalar_one_or_none()
    if scan is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scan not found")
    return scan


def to_scan_payload(scan: Scan, db: Session, results: Optional[ScanResults] = None) -> dict:
    computed = calculate_scan_results(scan.id, db)
    # The pipeline writes live progress/phase/counters into scan.results while
    # the scan runs; merge them over the freshly computed counts so the
    # frontend always sees real state.
    stored = scan.results if isinstance(scan.results, dict) else {}
    merged: Dict[str, Any] = {**computed}
    for key in ("progress", "phase", "processedMessages", "totalMessages",
                "totalAccounts", "discoveredAccounts", "emailSenders", "servicesFound",
                "recommendations"):
        if key in stored and stored[key] is not None:
            merged[key] = stored[key]
    # A finished scan's persisted counters are authoritative; a running scan's
    # live counters are too (they come from real Gmail processing).
    return {
        "id": str(scan.id),
        "userId": str(scan.user_id),
        "scanType": scan.scan_type,
        "status": scan.status,
        "startedAt": scan.started_at,
        "completedAt": scan.completed_at,
        "errorMessage": scan.error_message,
        "results": results or ScanResults(**merged),
    }


@router.post("", response_model=ScanResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=ScanResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
async def create_scan(
    body: Optional[CreateScanRequest] = None,
    background_tasks: BackgroundTasks = None,  # type: ignore[assignment]
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a scan and execute it against the connected Gmail account in the background."""
    scan_type = (body.scanType if body else None) or (body.scan_type if body else None) or "full_scan"

    scan = Scan(
        user_id=current_user.id,
        scan_type=scan_type,
        status=ScanStatus.PENDING.value,
        started_at=datetime.utcnow(),
        results={"progress": 0, "phase": "pending", "processedMessages": 0,
                 "totalMessages": 0, "recommendations": []},
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    # Real execution: the pipeline runs in a background task with its own DB
    # session and writes incremental progress into scan.results.
    background_tasks.add_task(run_scan, scan.id)

    return ScanResponse(**to_scan_payload(scan, db))


@router.post("/{scan_id}/cancel", response_model=ScanResponse)
async def cancel_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Request cancellation of a pending or running scan."""
    scan = require_scan_owner(scan_id, current_user, db)
    if scan.status in (ScanStatus.PENDING.value, ScanStatus.RUNNING.value):
        scan.status = ScanStatus.CANCELLED.value
        scan.completed_at = datetime.utcnow()
        db.commit()
        db.refresh(scan)
    return ScanResponse(**to_scan_payload(scan, db))


@router.get("", response_model=PaginatedScans)
@router.get("/", response_model=PaginatedScans, include_in_schema=False)
async def list_scans(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=200),
    page_size: int = Query(None, ge=1, le=200),
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List scans for the current user."""
    size = page_size or limit
    stmt = select(Scan).where(Scan.user_id == current_user.id)
    if status_filter:
        stmt = stmt.where(Scan.status == status_filter)
    stmt = stmt.order_by(desc(Scan.started_at))

    total = db.execute(select(func.count()).select_from(stmt.subquery())).scalar() or 0
    scans = db.execute(stmt.offset((page - 1) * size).limit(size)).scalars().all()

    items = []
    for scan in scans:
        account_count = db.execute(
            select(func.count(DiscoveredAccount.id)).where(DiscoveredAccount.scan_id == scan.id)
        ).scalar() or 0
        sender_count = db.execute(
            select(func.count(EmailSender.id)).where(EmailSender.scan_id == scan.id)
        ).scalar() or 0
        payload = to_scan_payload(scan, db)
        payload["accountCount"] = account_count
        payload["senderCount"] = sender_count
        items.append(ScanSummary(**payload))

    return PaginatedScans(
        items=items,
        total=total,
        page=page,
        limit=size,
        totalPages=(total + size - 1) // size if size else 0,
    )


@router.get("/{scan_id}", response_model=ScanResponse)
async def get_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scan = require_scan_owner(scan_id, current_user, db)
    return ScanResponse(**to_scan_payload(scan, db))


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scan(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a scan and (via cascade) its discovered accounts and senders."""
    scan = require_scan_owner(scan_id, current_user, db)
    db.delete(scan)
    db.commit()


@router.get("/{scan_id}/results", response_model=ScanResults)
async def get_scan_results(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    require_scan_owner(scan_id, current_user, db)
    return ScanResults(**calculate_scan_results(scan_id, db))


@router.get("/{scan_id}/accounts", response_model=List[dict])
async def get_scan_accounts(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Discovered accounts for a scan, in the frontend DiscoveredAccount shape."""
    scan = require_scan_owner(scan_id, current_user, db)

    accounts = db.execute(
        select(DiscoveredAccount)
        .where(DiscoveredAccount.scan_id == scan.id)
        .order_by(desc(DiscoveredAccount.confidence))
    ).scalars().all()

    result = []
    for account in accounts:
        service = get_service_ref(account.service_id, db)
        payload = to_account_response(account, service=service)
        payload["deletedAt"] = account.deleted_at if hasattr(account, "deleted_at") else None
        result.append(payload)

    return result


@router.get("/{scan_id}/senders", response_model=List[EmailSenderResponse])
async def get_scan_senders(
    scan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Email senders for a scan, in the frontend EmailSender shape."""
    scan = require_scan_owner(scan_id, current_user, db)

    senders = db.execute(
        select(EmailSender)
        .where(EmailSender.scan_id == scan.id)
        .order_by(desc(EmailSender.message_count))
    ).scalars().all()

    return [
        EmailSenderResponse(
            id=str(sender.id),
            senderEmail=sender.sender_email,
            senderDomain=sender.sender_domain,
            displayName=sender.display_name,
            category=sender.category,
            classificationConfidence=sender.classification_confidence or 0.0,
            firstDetectedAt=sender.first_detected_at,
            lastDetectedAt=sender.last_detected_at,
            messageCount=sender.message_count or 0,
            scanId=str(sender.scan_id),
        )
        for sender in senders
    ]
