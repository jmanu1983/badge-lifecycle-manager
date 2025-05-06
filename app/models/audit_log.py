"""Audit log model — immutable record of all badge lifecycle events."""

import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Text

from app.database import Base


class AuditLog(Base):
    """Immutable audit trail for badge lifecycle operations."""

    __tablename__ = "audit_logs"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    action = Column(String(50), nullable=False)         # PROVISION, ASSIGN, SUSPEND, REVOKE, etc.
    badge_id = Column(String(36), nullable=True)
    badge_number = Column(String(50))
    person_id = Column(String(36), nullable=True)
    personnel_nr = Column(String(50))
    operator = Column(String(100), default="system")     # Who performed the action
    details = Column(Text)                                # JSON-encoded extra details
    ip_address = Column(String(45))                       # Client IP

    def __repr__(self):
        return f"<AuditLog {self.action} badge={self.badge_number} @ {self.timestamp}>"
