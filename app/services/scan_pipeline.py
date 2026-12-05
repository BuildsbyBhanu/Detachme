"""Real scan execution pipeline.

Runs as a FastAPI BackgroundTask with its own DB session. Fetches message
metadata (headers only - never bodies) from the connected Gmail account,
runs the discovery rule engines and the spam/sender classifier, and writes
incremental progress into scan.results so the frontend can poll real state.

States: pending -> running -> completed | failed | cancelled.
No fake counts, no simulated progress: every number comes from Gmail responses.
"""
from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models.discovered_account import DiscoveredAccount
from app.models.email_sender import EmailSender
from app.models.gmail_connection import GmailConnection
from app.models.scan import Scan, ScanStatus
from app.models.service import Service
from app.services import gmail_client
from app.services.classification.email_classifier import EmailClassifier
from app.services.discovery.confidence_scorer import ConfidenceScorer
from app.services.discovery.domain_matcher import DomainMatcher
from app.services.discovery.email_analyzer import EmailAnalyzer
from app.services.gmail_client import GmailClient, GmailOAuthError, parse_sender
from app.token_crypto import decrypt_credentials, encrypt_credentials

logger = logging.getLogger("detachme.scan")

# Shared, stateless rule-engine instances (they are read-only / thread-safe here).
_classifier = EmailClassifier()
_analyzer = EmailAnalyzer()
_scorer = ConfidenceScorer()
_domain_matcher = DomainMatcher()

# Commit progress to the DB every N processed messages.
PROGRESS_COMMIT_INTERVAL = 10

# Scan-type specific Gmail query and limits.
SCAN_PROFILES = {
    "full_scan": {"query": "in:anywhere", "max_results": 500},
    "quick_scan": {"query": "in:inbox newer_than:30", "max_results": 100},
    "service_scan": {"query": "in:anywhere", "max_results": 50},
}


class ScanFailure(Exception):
    """Raised when a scan cannot continue; message goes to scan.error_message."""


def _set_results(db: Session, scan: Scan, results: Dict[str, Any]) -> None:
    scan.results = results


def _cancel_requested(db: Session, scan_id) -> bool:
    """Re-read the scan's status to pick up a cancel request from another session."""
    db.expire_all()
    status_row = db.execute(select(Scan.status).where(Scan.id == scan_id)).scalar_one_or_none()
    return status_row == ScanStatus.CANCELLED.value


def _get_access_token(db: Session, user_id) -> str:
    """Return a valid Gmail access token for the user, refreshing if needed."""
    conn = db.execute(
        select(GmailConnection).where(GmailConnection.user_id == user_id)
    ).scalar_one_or_none()
    if conn is None:
        raise ScanFailure(
            "No Gmail account is connected. Connect a Gmail account in Settings before starting a scan."
        )

    credentials = decrypt_credentials(conn.encrypted_credentials)
    if not credentials or not credentials.get("refresh_token"):
        raise ScanFailure(
            "The stored Gmail credentials are missing or unreadable. Reconnect the account in Settings."
        )

    # Always mint a fresh access token from the refresh token: we do not keep
    # long-lived access tokens around, so there is nothing to "reuse".
    try:
        tokens = gmail_client.refresh_access_token(credentials["refresh_token"])
    except GmailOAuthError as exc:
        raise ScanFailure(f"Gmail token refresh failed: {exc.message}")

    conn.encrypted_credentials = encrypt_credentials({
        "refresh_token": credentials["refresh_token"],
        "expires_at": tokens.expires_at.isoformat(),
        "scopes": tokens.scopes,
    })
    conn.last_used_at = datetime.utcnow()
    db.commit()
    return tokens.access_token


def _upsert_sender(db: Session, scan: Scan, sender: Dict[str, Optional[str]],
                   category: str, confidence: float, received_at: Optional[datetime]) -> None:
    """Create or update the EmailSender row for one sender within this scan."""
    email = sender.get("email")
    if not email:
        return
    row = db.execute(
        select(EmailSender).where(
            EmailSender.scan_id == scan.id,
            EmailSender.sender_email == email,
        )
    ).scalar_one_or_none()
    if row is None:
        row = EmailSender(
            user_id=scan.user_id,
            scan_id=scan.id,
            sender_email=email,
            sender_domain=sender.get("domain"),
            display_name=sender.get("name"),
            category=category,
            classification_confidence=confidence,
            first_detected_at=received_at or datetime.utcnow(),
        )
        db.add(row)
    row.message_count = (row.message_count or 0) + 1
    row.last_detected_at = received_at or datetime.utcnow()
    if confidence >= (row.classification_confidence or 0.0):
        row.category = category
        row.classification_confidence = confidence


def _upsert_account(db: Session, scan: Scan, sender: Dict[str, Optional[str]],
                    service: Optional[Service], category: str, confidence: float,
                    evidence_type: Optional[str]) -> None:
    """Create or strengthen a DiscoveredAccount for one sender within this scan."""
    email = sender.get("email")
    if not email:
        return
    domain = sender.get("domain")
    row = db.execute(
        select(DiscoveredAccount).where(
            DiscoveredAccount.scan_id == scan.id,
            DiscoveredAccount.email == email,
        )
    ).scalar_one_or_none()
    if row is None:
        row = DiscoveredAccount(
            user_id=scan.user_id,
            scan_id=scan.id,
            service_id=service.id if service else None,
            email=email,
            domain=domain,
            category=category,
            confidence=confidence,
            evidence_type=evidence_type,
            detected_at=datetime.utcnow(),
        )
        db.add(row)
    else:
        # Keep the strongest signal for this account within the scan.
        if confidence > (row.confidence or 0.0):
            row.confidence = confidence
            row.category = category
            row.service_id = service.id if service else row.service_id
            if evidence_type:
                row.evidence_type = evidence_type


def run_scan(scan_id) -> None:
    """Execute a scan end-to-end. Intended to run in a BackgroundTask."""
    db = SessionLocal()
    try:
        scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
        if scan is None:
            logger.error("Scan %s disappeared before execution", scan_id)
            return
        if scan.status == ScanStatus.CANCELLED.value:
            return

        scan.status = ScanStatus.RUNNING.value
        _set_results(db, scan, {
            "progress": 0, "phase": "preparing",
            "processedMessages": 0, "totalMessages": 0,
            "discoveredAccounts": 0, "emailSenders": 0,
            "recommendations": [],
        })
        db.commit()

        profile = SCAN_PROFILES.get(scan.scan_type, SCAN_PROFILES["full_scan"])

        # ── 1. Authenticate to Gmail ─────────────────────────────
        access_token = _get_access_token(db, scan.user_id)
        client = GmailClient(access_token)

        # ── 2. List message ids (metadata list only) ─────────────
        message_ids = client.list_message_ids(
            query=profile["query"],
            max_results=profile["max_results"],
        )
        total = len(message_ids)

        # ── 3. Process each message's metadata ───────────────────
        processed = 0
        for entry in message_ids:
            if _cancel_requested(db, scan.id):
                _set_results(db, scan, {
                    "progress": int(processed / max(total, 1) * 100),
                    "phase": "cancelled",
                    "processedMessages": processed,
                    "totalMessages": total,
                    "discoveredAccounts": _count(db, DiscoveredAccount, scan.id),
                    "emailSenders": _count(db, EmailSender, scan.id),
                    "recommendations": [],
                })
                db.commit()
                logger.info("Scan %s cancelled at %s/%s messages", scan.id, processed, total)
                return

            try:
                metadata = client.get_message_metadata(entry["id"])
            except GmailOAuthError:
                raise
            except Exception:  # a single bad message must not fail the scan
                metadata = None

            if metadata:
                headers = metadata.get("headers", {})
                subject = headers.get("Subject", "")
                sender = parse_sender(headers)
                snippet = metadata.get("snippet", "") or ""
                received_at = metadata.get("received_at")

                # Classification (subject + snippet only; bodies are never fetched).
                category, cat_confidence = _classifier.classify(subject, snippet, sender.get("domain"))

                # Sender statistics row.
                _upsert_sender(db, scan, sender, category, cat_confidence, received_at)

                # Discovery: registration evidence and/or known service domain.
                service = _domain_matcher.match(sender.get("domain")) if sender.get("domain") else None
                evidence = _analyzer.analyze_email(subject, snippet, sender.get("domain"))
                service_row: Optional[Service] = None
                if service:
                    service_row = db.execute(
                        select(Service).where(func.lower(Service.domain) == sender["domain"].lower())
                    ).scalar_one_or_none()

                if evidence or service:
                    signals = len(evidence)
                    recency_days = 365
                    if received_at:
                        recency_days = max((datetime.utcnow() - received_at).days, 0)
                    confidence = _scorer.score(
                        service_match=service is not None,
                        evidence_signals=signals,
                        is_popular_domain=True,
                        category=category,
                        recency_days=recency_days,
                    )
                    evidence_type = evidence[0].evidence_type if evidence else "domain_correlation"
                    _upsert_account(db, scan, sender, service_row, category, confidence, evidence_type)

            processed += 1
            if processed % PROGRESS_COMMIT_INTERVAL == 0 or processed == total:
                _set_results(db, scan, {
                    "progress": int(processed / max(total, 1) * 100),
                    "phase": "analyzing",
                    "processedMessages": processed,
                    "totalMessages": total,
                    "discoveredAccounts": _count(db, DiscoveredAccount, scan.id),
                    "emailSenders": _count(db, EmailSender, scan.id),
                    "recommendations": [],
                })
                db.commit()

        # ── 4. Complete ──────────────────────────────────────────
        accounts = _count(db, DiscoveredAccount, scan.id)
        senders = _count(db, EmailSender, scan.id)
        scan.status = ScanStatus.COMPLETED.value
        scan.completed_at = datetime.utcnow()
        scan.results = {
            "totalAccounts": accounts + senders,
            "discoveredAccounts": accounts,
            "emailSenders": senders,
            "servicesFound": _services_found(db, scan.id),
            "progress": 100,
            "phase": "completed",
            "processedMessages": processed,
            "totalMessages": total,
            "recommendations": _build_recommendations(db, scan),
        }
        db.commit()
        logger.info("Scan %s completed: %s messages, %s accounts, %s senders",
                    scan.id, total, accounts, senders)

    except ScanFailure as exc:
        db.rollback()
        _fail_scan(db, scan_id, str(exc))
    except GmailOAuthError as exc:
        db.rollback()
        _fail_scan(db, scan_id, f"Gmail API error: {exc.message}")
    except Exception as exc:  # unexpected - record and mark failed
        db.rollback()
        logger.exception("Scan %s failed unexpectedly", scan_id)
        _fail_scan(db, scan_id, f"Scan failed: {exc}")
    finally:
        db.close()


def _fail_scan(db: Session, scan_id, message: str) -> None:
    """Mark a scan failed with a user-safe message (never tokens/credentials)."""
    try:
        scan = db.execute(select(Scan).where(Scan.id == scan_id)).scalar_one_or_none()
        if scan is not None:
            scan.status = ScanStatus.FAILED.value
            scan.completed_at = datetime.utcnow()
            scan.error_message = message
            db.commit()
    except Exception:
        db.rollback()
        logger.exception("Could not persist failure for scan %s", scan_id)


def _count(db: Session, model, scan_id) -> int:
    from sqlalchemy import func

    return db.execute(
        select(func.count(model.id)).where(model.scan_id == scan_id)
    ).scalar() or 0


def _services_found(db: Session, scan_id) -> int:
    from sqlalchemy import func

    return db.execute(
        select(func.count(func.distinct(DiscoveredAccount.service_id))).where(
            DiscoveredAccount.scan_id == scan_id,
            DiscoveredAccount.service_id != None,  # noqa: E711
        )
    ).scalar() or 0


def _build_recommendations(db: Session, scan: Scan) -> List[str]:
    """Short, data-driven recommendations based on what the scan actually found."""
    from sqlalchemy import func

    recommendations: List[str] = []
    spam_rows = db.execute(
        select(EmailSender.category, func.count(EmailSender.id))
        .where(EmailSender.scan_id == scan.id)
        .group_by(EmailSender.category)
        .order_by(func.count(EmailSender.id).desc())
    ).all()

    for category, count in spam_rows:
        if category and category.lower() in ("marketing/spam", "news"):
            recommendations.append(
                f"Consider unsubscribing from {count} {category} sender(s)"
            )
    high_conf = db.execute(
        select(func.count(DiscoveredAccount.id)).where(
            DiscoveredAccount.scan_id == scan.id,
            DiscoveredAccount.confidence >= 0.9,
        )
    ).scalar() or 0
    if high_conf:
        recommendations.append(
            f"{high_conf} account(s) detected with high confidence - review them for cleanup"
        )
    if not recommendations:
        recommendations.append("Review discovered accounts for accuracy")
    return recommendations
