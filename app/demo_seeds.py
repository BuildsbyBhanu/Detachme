"""Demo data creation functions for testing and API demos."""
import uuid
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.orm import Session


def create_demo_user(db: Session) -> Optional["User"]:
    """Create a demo user for testing purposes."""
    from app.models.user import User
    from app.security import hash_password

    demo_email = f"demo_user_{uuid.uuid4().hex[:8]}@example.com"
    user = User(
        email=demo_email,
        hashed_password=hash_password("demo_password_123"),
    )
    db.add(user)

    from app.db import SessionLocal
    db.commit()
    db.refresh(user)
    return user


def create_demo_scan_data(db: Session, user) -> None:
    """Create sample scan data for the given user."""
    from app.models.scan import Scan, ScanStatus
    from app.models.service import Service
    from app.models.discovered_account import DiscoveredAccount
    from app.models.email_sender import EmailSender
    from app.models.cleanup_activity import CleanupActivity, CleanupAction, CleanupStatus

    # Create a scan
    scan = Scan(
        user_id=user.id,
        scan_type="full_scan",
        status=ScanStatus.COMPLETED.value,
        started_at=datetime.utcnow() - timedelta(hours=1),
        completed_at=datetime.utcnow(),
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    # Get some services as sources
    services = db.query(Service).limit(5).all()

    # Create discovered accounts
    sample_emails = [
        "account@amazon.com",
        "user@netflix.com",
        "test@facebook.com",
        "sample@tiktok.com",
        "demo@spotify.com",
    ]
    sample_domains = ["amazon.com", "netflix.com", "facebook.com", "tiktok.com", "spotify.com"]

    for i, (email, domain) in enumerate(zip(sample_emails, sample_domains)):
        svc = services[i] if i < len(services) else None
        acc = DiscoveredAccount(
            user_id=user.id,
            scan_id=scan.id,
            service_id=svc.id if svc else None,
            email=email,
            domain=domain,
            category=svc.category if svc else "Entertainment",
            confidence=round(0.75 + (i * 0.05), 2),
            evidence_type="email_confirmation",
            account_status="active",
            cleanup_status=CleanupStatus.NOT_STARTED.value,
            detected_at=datetime.utcnow() - timedelta(days=30 + i),
        )
        db.add(acc)
        db.commit()
        db.refresh(acc)

        # Create a cleanup activity for one of them
        if i == 0:
            cleanup = CleanupActivity(
                user_id=user.id,
                discovered_account_id=acc.id,
                action=CleanupAction.REQUEST_DELETION,
                status=CleanupStatus.PENDING.value,
                notes="Pending deletion request sent",
            )
            db.add(cleanup)

    # Create sample email senders
    senders = [
        ("newsletter@amazon.com", "Amazon Newsletter", "Marketing/Spam"),
        ("updates@netflix.com", "Netflix Updates", "Entertainment"),
        ("security@tiktok.com", "TikTok Security", "Security"),
        ("promotions@facebook.com", "Facebook Promotions", "Marketing/Spam"),
    ]

    for sender_email, display, category in senders:
        sender = EmailSender(
            user_id=user.id,
            scan_id=scan.id,
            sender_email=sender_email,
            sender_domain=sender_email.split("@")[1],
            display_name=display,
            category=category,
            classification_confidence=0.85,
            first_detected_at=datetime.utcnow() - timedelta(days=7),
            last_detected_at=datetime.utcnow(),
            message_count=15,
        )
        db.add(sender)

    db.commit()
