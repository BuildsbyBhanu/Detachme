import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import Column, String, DateTime, ForeignKey, Text, Index
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.types import UUID


class CleanupAction(str, Enum):
    REQUEST_DELETION = "request_deletion"
    UNSUBSCRIBE = "unsubscribe"
    DOWNLOAD_DATA = "download_data"
    DISABLE_AD_PERSONALIZATION = "disable_ad_personalization"
    MANUAL_REVIEW = "manual_review"
    MARK_AS_IGNORED = "mark_as_ignored"
    CONTACT_SUPPORT = "contact_support"


class CleanupStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class CleanupActivity(Base):
    __tablename__ = "cleanup_activities"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    discovered_account_id = Column(UUID(as_uuid=True), ForeignKey("discovered_accounts.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False, default=CleanupStatus.PENDING.value)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    discovered_account = relationship("DiscoveredAccount", back_populates="cleanup_activities")

    __table_args__ = (
        Index("ix_cleanup_activities_user_id", "user_id"),
        Index("ix_cleanup_activities_discovered_account_id", "discovered_account_id"),
        Index("ix_cleanup_activities_status", "status"),
        Index("ix_cleanup_activities_user_id_status", "user_id", "status"),
        Index("ix_cleanup_activities_created_at", "created_at"),
    )

    def __repr__(self):
        return f"<CleanupActivity(id={self.id}, action={self.action}, status={self.status})>"