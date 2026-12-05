"""Privacy endpoints (/api/v1/privacy).

User-controlled data settings: privacy preferences, data summary/export,
history deletion, and full account deletion with confirmation code.
"""
import secrets
import uuid
from datetime import date, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr
from sqlalchemy import delete as sa_delete
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.user import User
from app.models.discovered_account import DiscoveredAccount
from app.models.scan import Scan
from app.models.cleanup_activity import CleanupActivity
from app.models.gmail_connection import GmailConnection
from app.routers.auth import get_current_user

router = APIRouter(tags=["Privacy"])

DEFAULT_PRIVACY_SETTINGS = {
    "data_retention_days": 730,  # 2 years
    "auto_cleanup_enabled": False,
    "notifications_enabled": True,
    "theme": "system",
    "encrypt_local_data": True,
}

# In-memory confirmation codes for account deletion (short-lived, per-user).
# Deliberately not persisted: codes expire with the process and are never logged.
_deletion_codes: dict[str, tuple[str, datetime]] = {}
DELETION_CODE_TTL_MINUTES = 15


# ── Schemas ───────────────────────────────────────────────────────

class PrivacySettingsSchema(BaseModel):
    data_retention_days: int = DEFAULT_PRIVACY_SETTINGS["data_retention_days"]
    auto_cleanup_enabled: bool = DEFAULT_PRIVACY_SETTINGS["auto_cleanup_enabled"]
    notifications_enabled: bool = DEFAULT_PRIVACY_SETTINGS["notifications_enabled"]
    theme: str = DEFAULT_PRIVACY_SETTINGS["theme"]
    encrypt_local_data: bool = DEFAULT_PRIVACY_SETTINGS["encrypt_local_data"]
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class DataExportResponse(BaseModel):
    total_discovered_accounts: int
    total_scans: int
    total_cleanup_activities: int
    data_retention_days: int = DEFAULT_PRIVACY_SETTINGS["data_retention_days"]


class DeleteHistoryRequest(BaseModel):
    older_than_days: Optional[int] = 365


class AccountDeletionRequest(BaseModel):
    email: EmailStr
    userId: str
    confirmationCode: str


class DeletionCodeResponse(BaseModel):
    message: str
    expiresInMinutes: int
    confirmationCode: str


class DeleteAccountResponse(BaseModel):
    success: bool
    message: str


# ── Helpers ───────────────────────────────────────────────────────

def _get_settings_dict(user: User) -> dict:
    settings_dict = dict(DEFAULT_PRIVACY_SETTINGS)
    if isinstance(user.privacy_settings, dict):
        settings_dict.update(user.privacy_settings)
    return settings_dict


# ── Settings ──────────────────────────────────────────────────────

@router.get("/settings", response_model=PrivacySettingsSchema)
async def get_privacy_settings(
    current_user: User = Depends(get_current_user),
):
    """Return the current user's privacy settings (defaults when unset)."""
    values = _get_settings_dict(current_user)
    return PrivacySettingsSchema(
        **values,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
    )


@router.put("/settings", response_model=PrivacySettingsSchema)
async def update_privacy_settings(
    body: PrivacySettingsSchema,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update the current user's privacy settings (partial updates allowed)."""
    stored = _get_settings_dict(current_user)
    incoming = body.model_dump(exclude={"created_at", "updated_at"}, exclude_unset=True)
    stored.update(incoming)

    if stored["theme"] not in ("light", "dark", "system"):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="theme must be light, dark or system")
    if not (1 <= int(stored["data_retention_days"]) <= 3650):
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="data_retention_days must be between 1 and 3650")

    current_user.privacy_settings = stored
    current_user.updated_at = datetime.utcnow()
    db.commit()

    return PrivacySettingsSchema(
        **stored,
        created_at=current_user.created_at,
        updated_at=current_user.updated_at,
    )


# ── Data summary ──────────────────────────────────────────────────

@router.get("/data", response_model=DataExportResponse)
async def get_data_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Summarise what personal data is stored about the user."""
    account_count = db.execute(
        select(func.count(DiscoveredAccount.id)).where(DiscoveredAccount.user_id == current_user.id)
    ).scalar() or 0

    scan_count = db.execute(
        select(func.count(Scan.id)).where(Scan.user_id == current_user.id)
    ).scalar() or 0

    cleanup_count = db.execute(
        select(func.count(CleanupActivity.id)).where(CleanupActivity.user_id == current_user.id)
    ).scalar() or 0

    stored = _get_settings_dict(current_user)
    return DataExportResponse(
        total_discovered_accounts=account_count,
        total_scans=scan_count,
        total_cleanup_activities=cleanup_count,
        data_retention_days=stored["data_retention_days"],
    )


# ── Data export (real, machine-readable) ──────────────────────────

@router.get("/export")
async def export_my_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export every piece of personal data DetachMe holds about the user."""
    accounts = db.execute(
        select(DiscoveredAccount).where(DiscoveredAccount.user_id == current_user.id)
    ).scalars().all()
    scans = db.execute(
        select(Scan).where(Scan.user_id == current_user.id)
    ).scalars().all()
    activities = db.execute(
        select(CleanupActivity).where(CleanupActivity.user_id == current_user.id)
    ).scalars().all()

    def row(obj, fields):
        out = {}
        for f in fields:
            v = getattr(obj, f, None)
            if isinstance(v, uuid.UUID):
                v = str(v)
            elif isinstance(v, datetime):
                v = v.isoformat()
            out[f] = v
        return out

    return {
        "exported_at": datetime.utcnow().isoformat(),
        "account": {
            "id": str(current_user.id),
            "email": current_user.email,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        },
        "privacy_settings": _get_settings_dict(current_user),
        "discovered_accounts": [
            row(a, ["id", "email_address", "sender_name", "service_name", "category",
                    "confidence", "first_seen", "last_seen", "scan_id"])
            for a in accounts
        ],
        "scans": [
            row(s, ["id", "status", "started_at", "completed_at", "total_messages",
                    "discovered_count", "results"])
            for s in scans
        ],
        "cleanup_activities": [
            row(c, ["id", "action", "status", "performed_at", "notes", "discovered_account_id"])
            for c in activities
        ],
    }


# ── History deletion ──────────────────────────────────────────────

@router.post("/delete-history", response_model=DeleteAccountResponse)
async def delete_history(
    body: DeleteHistoryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete scan/cleanup records older than a given number of days."""
    days = body.older_than_days or 365
    cutoff_date = date.today() - timedelta(days=days)

    scan_ids = db.execute(
        select(Scan.id).where(Scan.user_id == current_user.id, Scan.started_at < cutoff_date)
    ).scalars().all()

    deleted = 0
    for scan_id in scan_ids:
        da_ids = db.execute(
            select(DiscoveredAccount.id).where(DiscoveredAccount.scan_id == scan_id)
        ).scalars().all()
        if da_ids:
            db.execute(sa_delete(CleanupActivity).where(CleanupActivity.discovered_account_id.in_(da_ids)))
            db.execute(sa_delete(DiscoveredAccount).where(DiscoveredAccount.id.in_(da_ids)))
        db.execute(sa_delete(Scan).where(Scan.id == scan_id))
        deleted += 1

    db.commit()
    return DeleteAccountResponse(success=True, message=f"Deleted {deleted} scan(s) and their data older than {days} days")


# ── Account deletion (two-step, with confirmation code) ───────────

@router.post("/delete-account/request-code", response_model=DeletionCodeResponse)
async def request_deletion_code(
    current_user: User = Depends(get_current_user),
):
    """Issue a short-lived confirmation code required to delete the account.

    The code is shown to the authenticated user in the API response; it is
    never logged and expires in 15 minutes.
    """
    code = "".join(secrets.choice("0123456789ABCDEFGHJKMNPQRSTUVWXYZ") for _ in range(8))
    _deletion_codes[str(current_user.id)] = (code, datetime.utcnow() + timedelta(minutes=DELETION_CODE_TTL_MINUTES))
    return DeletionCodeResponse(
        message="Confirmation code issued. It expires shortly - use it to confirm account deletion.",
        expiresInMinutes=DELETION_CODE_TTL_MINUTES,
        confirmationCode=code,
    )


@router.post("/delete-account", response_model=DeleteAccountResponse)
async def delete_account(
    body: AccountDeletionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently delete the account and all associated data.

    Requires the account's own email, user id, and a valid confirmation code.
    """
    if body.email.lower() != current_user.email.lower() or body.userId != str(current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Email or user ID does not match the authenticated account")

    entry = _deletion_codes.pop(str(current_user.id), None)
    if not entry or entry[0] != body.confirmationCode.strip().upper() or entry[1] < datetime.utcnow():
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or expired confirmation code")

    # Delete all associated data explicitly (not relying on DB cascade).
    scan_ids = db.execute(
        select(Scan.id).where(Scan.user_id == current_user.id)
    ).scalars().all()

    for scan_id in scan_ids:
        da_ids = db.execute(
            select(DiscoveredAccount.id).where(DiscoveredAccount.scan_id == scan_id)
        ).scalars().all()
        if da_ids:
            db.execute(sa_delete(CleanupActivity).where(CleanupActivity.discovered_account_id.in_(da_ids)))
            db.execute(sa_delete(DiscoveredAccount).where(DiscoveredAccount.id.in_(da_ids)))
    db.execute(sa_delete(Scan).where(Scan.user_id == current_user.id))
    db.execute(sa_delete(CleanupActivity).where(CleanupActivity.user_id == current_user.id))
    db.execute(sa_delete(GmailConnection).where(GmailConnection.user_id == current_user.id))

    user = db.execute(select(User).where(User.id == current_user.id)).scalar_one_or_none()
    if user:
        db.delete(user)

    db.commit()
    return DeleteAccountResponse(success=True, message="User account and all associated data have been permanently deleted")
