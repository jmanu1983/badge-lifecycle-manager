"""Person model — badge holders."""

import uuid
from datetime import datetime

from sqlalchemy import Column, String, DateTime, Boolean
from sqlalchemy.orm import relationship

from app.database import Base


class Person(Base):
    """A person who can be assigned one or more badges."""

    __tablename__ = "persons"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    personnel_nr = Column(String(50), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(200))
    company = Column(String(200))
    department = Column(String(200))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    badges = relationship("Badge", back_populates="person", lazy="selectin")

    def __repr__(self):
        return f"<Person {self.personnel_nr}: {self.last_name}, {self.first_name}>"
