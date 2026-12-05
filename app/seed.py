"""Database seed functions for populating the services table."""
from __future__ import annotations

from pathlib import Path
from typing import List, Dict, Any, Optional
import json

from sqlalchemy.orm import Session


_SERVICES_DB_PATH = Path(__file__).parent / "services" / "discovery" / "service_database.json"


def load_service_database() -> List[Dict[str, Any]]:
    """Load the raw service definitions from the JSON file."""
    try:
        with open(_SERVICES_DB_PATH, encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        data = []
    return data


def seed_services(db: Session, services: Optional[List[Dict[str, Any]]] = None) -> int:
    """
    Seed the database with service definitions.

    Returns the number of services inserted.
    """
    if services is None:
        services = load_service_database()

    from app.models.service import Service

    inserted = 0
    for svc in services:
        # Check if already present
        existing = db.execute(
            Service.__table__.select().where(Service.domain == svc["domain"])
        ).first()
        if existing:
            continue

        service = Service(
            name=svc["name"],
            domain=svc["domain"],
            alternative_domains=",".join(svc.get("alternative_domains", [])),
            category=svc["category"],
            official_url=svc.get("official_url"),
            deletion_url=svc.get("deletion_url"),
            privacy_url=svc.get("privacy_url"),
            unsubscribe_url=svc.get("unsubscribe_url"),
        )
        db.add(service)
        inserted += 1

    db.commit()
    return inserted


def get_or_create_services(db: Session) -> List[Service]:
    """Return list of all services, seeding if empty."""
    from app.models.service import Service

    count = db.execute(
        Service.__table__.select()
    ).rowcount or db.execute(
        Service.__table__.select().with_only_columns([Service.id])
    ).rowcount or 0

    if count == 0:
        seed_services(db)

    return db.execute(Service.__table__.select()).scalars().all()
