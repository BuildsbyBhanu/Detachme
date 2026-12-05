import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.db import Base
from app.models.types import UUID


class GmailConnection(Base):
    __tablename__ = "gmail_connections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    google_email = Column(String(255), nullable=False, index=True)
    encrypted_credentials = Column(String(2000), nullable=True)
    connected_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_used_at = Column(DateTime, nullable=True)

    user = relationship("User", backref="gmail_connections")

    def __repr__(self):
        return f"<GmailConnection(id={self.id}, email={self.google_email})>"
