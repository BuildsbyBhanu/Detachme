import uuid
from sqlalchemy import Column, String

from app.db import Base
from app.models.types import UUID


class Service(Base):
    __tablename__ = "services"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, unique=True, index=True)
    domain = Column(String(255), nullable=False, unique=True, index=True)
    alternative_domains = Column(String(), nullable=True)  # JSON array stored as string or use TEXT
    category = Column(String(100), nullable=False, index=True)
    official_url = Column(String(512), nullable=True)
    deletion_url = Column(String(512), nullable=True)
    privacy_url = Column(String(512), nullable=True)
    unsubscribe_url = Column(String(512), nullable=True)

    def __repr__(self):
        return f"<Service(name={self.name}, domain={self.domain}, category={self.category})>"
