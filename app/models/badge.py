"""Badge model — access control credentials with lifecycle states."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Enum, ForeignKey, Integer
from sqlalchemy.orm import relationship

from app.database import Base


class BadgeStatus(str, enum.Enum):
    """Badge lifecycle states."""

    PROVISIONED = "PROVISIONED"   # Created, not yet assigned
    ACTIVE = "ACTIVE"             # Assigned and in use
    SUSPENDED = "SUSPENDED"       # Temporarily disabled
    REVOKED = "REVOKED"           # Permanently disabled
    EXPIRED = "EXPIRED"           # Past validity date
    LOST = "LOST"                 # Reported lost
    RETURNED = "RETURNED"         # Physically returned


class Badge(Base):
    """An access control badge/card with full lifecycle tracking."""

    __tablename__ = "badges"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    badge_number = Column(String(50), unique=True, nullable=False, index=True)
    badge_type = Column(String(50), default="DESFire EV2")
    status = Column(Enum(BadgeStatus), default=BadgeStatus.PROVISIONED, nullable=False)
    person_id = Column(String(36), ForeignKey("persons.id"), nullable=True)

    # Validity window
    valid_from = Column(DateTime, nullable=True)
    valid_to = Column(DateTime, nullable=True)

    # Physical card attributes
    uid = Column(String(20))              # Card UID (hex)
    technology = Column(String(50))       # MIFARE DESFire, HID iCLASS, etc.
    facility_code = Column(Integer)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    assigned_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    revoke_reason = Column(String(500))

    person = relationship("Person", back_populates="badges")

    def __repr__(self):
        return f"<Badge {self.badge_number} [{self.status.value}]>"
