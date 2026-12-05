import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.types import UUID, PortableJSON


# Kept as an alias so existing imports keep working.
JSONB = PortableJSON


class ScanStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ScanType(str, Enum):
    FULL_SCAN = "full_scan"
    QUICK_SCAN = "quick_scan"
    SERVICE_SCAN = "service_scan"


class Scan(Base):
    __tablename__ = "scans"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    scan_type = Column(String(50), nullable=False, default=ScanType.FULL_SCAN.value)
    status = Column(String(20), nullable=False, default=ScanStatus.PENDING.value)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    results = Column(JSONB, nullable=True)
    error_message = Column(Text, nullable=True)

    user = relationship("User", backref="scans")
    discovered_accounts = relationship("DiscoveredAccount", back_populates="scan", cascade="all, delete-orphan")
    email_senders = relationship("EmailSender", back_populates="scan", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_scans_user_id", "user_id"),
        Index("ix_scans_status", "status"),
        Index("ix_scans_user_id_status", "user_id", "status"),
        Index("ix_scans_started_at", "started_at"),
    )

    def __repr__(self):
        return f"<Scan(id={self.id}, type={self.scan_type}, status={self.status})>"
