import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Float, Index
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.types import UUID


class EmailSender(Base):
    __tablename__ = "email_senders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    scan_id = Column(UUID(as_uuid=True), ForeignKey("scans.id", ondelete="CASCADE"), nullable=False)
    sender_email = Column(String(255), nullable=False, index=True)
    sender_domain = Column(String(255), nullable=True)
    display_name = Column(String(255), nullable=True)
    category = Column(String(100), nullable=True, index=True)
    classification_confidence = Column(Float, nullable=False, default=0.0)
    first_detected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_detected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    message_count = Column(Integer, nullable=False, default=0)

    scan = relationship("Scan", back_populates="email_senders")

    __table_args__ = (
        Index("ix_email_senders_user_id", "user_id"),
        Index("ix_email_senders_scan_id", "scan_id"),
        Index("ix_email_senders_user_id_category", "user_id", "category"),
        Index("ix_email_senders_sender_domain", "sender_domain"),
        Index("ix_email_senders_detection_range", "first_detected_at", "last_detected_at"),
    )

    def __repr__(self):
        return f"<EmailSender(sender={self.sender_email}, category={self.category})>"
