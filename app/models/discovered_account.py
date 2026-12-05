import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import Column, String, DateTime, ForeignKey, Float, Index
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.types import UUID


class AccountStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DELETED = "deleted"
    UNKNOWN = "unknown"


class CleanupStatus(str, Enum):
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class EvidenceType(str, Enum):
    EMAIL_CONFIRMATION = "email_confirmation"
    PROFILE_PICTURE = "profile_picture"
    USERNAME_MATCH = "username_match"
    DOMAIN_CORRELATION = "domain_correlation"
    RECOVERY_EMAIL = "recovery_email"
    PHONE_MATCH = "phone_match"


CONFIDENCE_LEVELS = {
    "confirmed": 0.9,
    "likely": 0.7,
    "possible": 0.5,
    "unverified": 0.3,
}


class DiscoveredAccount(Base):
    __tablename__ = "discovered_accounts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    scan_id = Column(UUID(as_uuid=True), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False)
    service_id = Column(UUID(as_uuid=True), ForeignKey("services.id", ondelete="SET NULL"), nullable=True)
    email = Column(String(255), nullable=False, index=True)
    domain = Column(String(255), nullable=True, index=True)
    category = Column(String(100), nullable=True, index=True)
    confidence = Column(Float, nullable=False, default=0.0)
    evidence_type = Column(String(100), nullable=True)
    account_status = Column(String(20), nullable=False, default=AccountStatus.UNKNOWN.value)
    cleanup_status = Column(String(20), nullable=False, default=CleanupStatus.NOT_STARTED.value)
    detected_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    scan = relationship("Scan", back_populates="discovered_accounts")
    cleanup_activities = relationship("CleanupActivity", back_populates="discovered_account", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_discovered_accounts_user_id", "user_id"),
        Index("ix_discovered_accounts_scan_id", "scan_id"),
        Index("ix_discovered_accounts_cleanup_status", "cleanup_status"),
        Index("ix_discovered_accounts_user_id_cleanup_status", "user_id", "cleanup_status"),
        Index("ix_discovered_accounts_confidence", "confidence"),
    )

    @property
    def confidence_label(self) -> str:
        if self.confidence >= 0.9:
            return "confirmed"
        elif self.confidence >= 0.7:
            return "likely"
        elif self.confidence >= 0.5:
            return "possible"
        return "unverified"

    def __repr__(self):
        return f"<DiscoveredAccount(email={self.email}, service={self.category}, confidence={self.confidence:.2f})>"
