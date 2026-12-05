from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any

from app.db import get_db
from app.config import settings
from app.models.service import Service
from app.models.user import User
from app.seed import seed_services
from app.demo_seeds import create_demo_user, create_demo_scan_data
from sqlalchemy.orm import Session
from sqlalchemy import select

router = APIRouter(tags=["Demo"])


# ── Schemas ───────────────────────────────────────────────────────

class SeedResponse(BaseModel):
    seeded: bool
    services_count: int
    message: str


class ResetResponse(BaseModel):
    reset: bool
    message: str


class ErrorResponse(BaseModel):
    detail: str


# ── Helpers ───────────────────────────────────────────────────────

def require_admin():
    """Demo endpoints are only available when DEBUG is explicitly enabled.

    Reads the real settings object (which loads .env) instead of os.getenv,
    so the gate matches how DEBUG is actually configured.
    """
    if not settings.DEBUG:
        raise HTTPException(status_code=403, detail="Demo/reset endpoints only available in DEBUG mode")


# ── Endpoints ─────────────────────────────────────────────────────

@router.get("/services", response_model=List[Dict[str, Any]], dependencies=[Depends(require_admin)])
async def list_demo_services(db: Session = Depends(get_db)):
    """List all service records in the demo database."""
    services = db.execute(select(Service)).scalars().all()
    return [
        {
            "id": str(s.id),
            "name": s.name,
            "domain": s.domain,
            "category": s.category,
            "official_url": s.official_url,
            "deletion_url": s.deletion_url,
            "privacy_url": s.privacy_url,
        }
        for s in services
    ]


@router.post("/seed-services", response_model=SeedResponse, dependencies=[Depends(require_admin)])
async def seed_demo_data(db: Session = Depends(get_db)):
    """Populate the services table with real-world categories and links."""
    count = seed_services(db)
    return SeedResponse(
        seeded=True,
        services_count=count,
        message=f"Successfully seeded {count} services.",
    )


@router.post("/reset-demo", response_model=ResetResponse, dependencies=[Depends(require_admin)])
async def reset_demo_data(db: Session = Depends(get_db)):
    """Create fresh demo user + scan data from scratch."""
    from app.models.user import User as UserModel
    from sqlalchemy import text

    # Clear existing demo data
    db.execute(text("DELETE FROM cleanup_activities"))
    db.execute(text("DELETE FROM discovered_accounts"))
    db.execute(text("DELETE FROM email_senders"))
    db.execute(text("DELETE FROM scans"))
    db.execute(text("DELETE FROM gmail_connections"))
    db.execute(text("DELETE FROM users WHERE email LIKE 'demo%'"))
    db.commit()

    # Recreate demo
    user = create_demo_user(db)
    if user is None:
        raise HTTPException(status_code=500, detail="Failed to create demo user")
    create_demo_scan_data(db, user)

    return ResetResponse(reset=True, message="Demo data has been recreated successfully.")
