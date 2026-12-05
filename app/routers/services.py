"""Services catalog endpoints (GET /api/v1/services)."""
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.discovered_account import DiscoveredAccount
from app.models.service import Service
from app.models.user import User
from app.routers.auth import get_current_user

router = APIRouter(tags=["Services"])


def _split_domains(raw: Optional[str]) -> Optional[List[str]]:
    if not raw:
        return None
    parts = [part.strip() for part in raw.replace(";", ",").split(",")]
    return [part for part in parts if part] or None


def to_service_response(service: Service) -> "ServiceResponse":
    return ServiceResponse(
        id=str(service.id),
        name=service.name,
        domain=service.domain,
        alternativeDomains=_split_domains(service.alternative_domains),
        category=service.category or "other",
        officialUrl=service.official_url,
        deletionUrl=service.deletion_url,
        privacyUrl=service.privacy_url,
        unsubscribeUrl=service.unsubscribe_url,
    )


class ServiceResponse(BaseModel):
    id: str
    name: str
    domain: str
    alternativeDomains: Optional[List[str]] = None
    category: str
    officialUrl: Optional[str] = None
    deletionUrl: Optional[str] = None
    privacyUrl: Optional[str] = None
    unsubscribeUrl: Optional[str] = None


@router.get("", response_model=List[ServiceResponse])
async def list_services(
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Return the known-services catalog."""
    stmt = select(Service)
    if category:
        stmt = stmt.where(Service.category == category)
    if search:
        pattern = f"%{search.lower()}%"
        stmt = stmt.where(Service.name.ilike(pattern))
    stmt = stmt.order_by(Service.name)
    services = db.execute(stmt).scalars().all()
    return [to_service_response(s) for s in services]


@router.get("/{service_id}", response_model=ServiceResponse)
async def get_service(
    service_id: str,
    db: Session = Depends(get_db),
):
    """Return a single service by id or domain."""
    service = db.execute(select(Service).where(Service.id == service_id)).scalar_one_or_none()
    if service is None:
        service = db.execute(select(Service).where(Service.domain == service_id)).scalar_one_or_none()
    if service is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")
    return to_service_response(service)


@router.get("/{service_id}/accounts", response_model=List[dict])
async def list_service_accounts(
    service_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return the current user accounts discovered for one service."""
    service = db.execute(select(Service).where(Service.id == service_id)).scalar_one_or_none()
    if service is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Service not found")

    accounts = db.execute(
        select(DiscoveredAccount).where(
            DiscoveredAccount.user_id == current_user.id,
            DiscoveredAccount.service_id == service.id,
        )
    ).scalars().all()

    from app.routers.accounts import to_account_response

    return [to_account_response(a, service=to_service_response(service)) for a in accounts]
