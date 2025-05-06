"""Badge CRUD and lifecycle management endpoints."""

import json
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Badge, BadgeStatus, Person, AuditLog

router = APIRouter()


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class BadgeCreate(BaseModel):
    badge_number: str = Field(..., min_length=1, max_length=50)
    badge_type: str = "DESFire EV2"
    technology: Optional[str] = "MIFARE DESFire"
    uid: Optional[str] = None
    facility_code: Optional[int] = None


class BadgeAssign(BaseModel):
    person_id: str
    valid_from: Optional[datetime] = None
    valid_to: Optional[datetime] = None


class BadgeAction(BaseModel):
    reason: Optional[str] = None


class BadgeResponse(BaseModel):
    id: str
    badge_number: str
    badge_type: str
    status: str
    person_id: Optional[str]
    uid: Optional[str]
    technology: Optional[str]
    valid_from: Optional[datetime]
    valid_to: Optional[datetime]
    created_at: datetime
    assigned_at: Optional[datetime]

    class Config:
        from_attributes = True


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def log_action(db: Session, action: str, badge: Badge, request: Request,
               person: Person = None, details: str = None):
    """Write an immutable audit log entry."""
    entry = AuditLog(
        action=action,
        badge_id=badge.id,
        badge_number=badge.badge_number,
        person_id=person.id if person else badge.person_id,
        personnel_nr=person.personnel_nr if person else None,
        operator="api",
        details=details,
        ip_address=request.client.host if request.client else None,
    )
    db.add(entry)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.get("/", response_model=list[BadgeResponse])
def list_badges(
    status: Optional[BadgeStatus] = None,
    person_id: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List badges with optional filtering."""
    q = db.query(Badge)
    if status:
        q = q.filter(Badge.status == status)
    if person_id:
        q = q.filter(Badge.person_id == person_id)
    return q.order_by(Badge.created_at.desc()).offset(skip).limit(limit).all()


@router.get("/{badge_id}", response_model=BadgeResponse)
def get_badge(badge_id: str, db: Session = Depends(get_db)):
    """Get a single badge by ID."""
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise HTTPException(status_code=404, detail="Badge not found")
    return badge


@router.post("/", response_model=BadgeResponse, status_code=201)
def provision_badge(data: BadgeCreate, request: Request, db: Session = Depends(get_db)):
    """Provision a new badge (status: PROVISIONED)."""
    existing = db.query(Badge).filter(Badge.badge_number == data.badge_number).first()
    if existing:
        raise HTTPException(status_code=409, detail="Badge number already exists")

    badge = Badge(
        badge_number=data.badge_number,
        badge_type=data.badge_type,
        technology=data.technology,
        uid=data.uid,
        facility_code=data.facility_code,
        status=BadgeStatus.PROVISIONED,
    )
    db.add(badge)
    db.flush()
    log_action(db, "PROVISION", badge, request)
    db.commit()
    db.refresh(badge)
    return badge


@router.post("/{badge_id}/assign", response_model=BadgeResponse)
def assign_badge(badge_id: str, data: BadgeAssign, request: Request, db: Session = Depends(get_db)):
    """Assign a badge to a person."""
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise HTTPException(status_code=404, detail="Badge not found")
    if badge.status not in (BadgeStatus.PROVISIONED, BadgeStatus.RETURNED):
        raise HTTPException(status_code=400, detail=f"Cannot assign badge in {badge.status.value} state")

    person = db.query(Person).filter(Person.id == data.person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")

    # Check max badges per person
    active_count = db.query(Badge).filter(
        Badge.person_id == person.id, Badge.status == BadgeStatus.ACTIVE
    ).count()
    if active_count >= settings.MAX_BADGES_PER_PERSON:
        raise HTTPException(status_code=400, detail=f"Person already has {active_count} active badges (max: {settings.MAX_BADGES_PER_PERSON})")

    now = datetime.utcnow()
    badge.person_id = person.id
    badge.status = BadgeStatus.ACTIVE
    badge.assigned_at = now
    badge.valid_from = data.valid_from or now
    badge.valid_to = data.valid_to or (now + timedelta(days=settings.DEFAULT_VALIDITY_DAYS))

    log_action(db, "ASSIGN", badge, request, person, json.dumps({
        "valid_from": badge.valid_from.isoformat(),
        "valid_to": badge.valid_to.isoformat(),
    }))
    db.commit()
    db.refresh(badge)
    return badge


@router.post("/{badge_id}/suspend", response_model=BadgeResponse)
def suspend_badge(badge_id: str, data: BadgeAction, request: Request, db: Session = Depends(get_db)):
    """Temporarily suspend a badge."""
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise HTTPException(status_code=404, detail="Badge not found")
    if badge.status != BadgeStatus.ACTIVE:
        raise HTTPException(status_code=400, detail="Only active badges can be suspended")

    badge.status = BadgeStatus.SUSPENDED
    log_action(db, "SUSPEND", badge, request, details=data.reason)
    db.commit()
    db.refresh(badge)
    return badge


@router.post("/{badge_id}/reactivate", response_model=BadgeResponse)
def reactivate_badge(badge_id: str, request: Request, db: Session = Depends(get_db)):
    """Reactivate a suspended badge."""
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise HTTPException(status_code=404, detail="Badge not found")
    if badge.status != BadgeStatus.SUSPENDED:
        raise HTTPException(status_code=400, detail="Only suspended badges can be reactivated")

    badge.status = BadgeStatus.ACTIVE
    log_action(db, "REACTIVATE", badge, request)
    db.commit()
    db.refresh(badge)
    return badge


@router.post("/{badge_id}/revoke", response_model=BadgeResponse)
def revoke_badge(badge_id: str, data: BadgeAction, request: Request, db: Session = Depends(get_db)):
    """Permanently revoke a badge."""
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise HTTPException(status_code=404, detail="Badge not found")
    if badge.status in (BadgeStatus.REVOKED, BadgeStatus.RETURNED):
        raise HTTPException(status_code=400, detail=f"Badge already {badge.status.value}")

    badge.status = BadgeStatus.REVOKED
    badge.revoked_at = datetime.utcnow()
    badge.revoke_reason = data.reason
    log_action(db, "REVOKE", badge, request, details=data.reason)
    db.commit()
    db.refresh(badge)
    return badge


@router.post("/{badge_id}/report-lost", response_model=BadgeResponse)
def report_lost(badge_id: str, data: BadgeAction, request: Request, db: Session = Depends(get_db)):
    """Report a badge as lost (immediately blocks it)."""
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise HTTPException(status_code=404, detail="Badge not found")

    badge.status = BadgeStatus.LOST
    badge.revoked_at = datetime.utcnow()
    badge.revoke_reason = data.reason or "Reported lost"
    log_action(db, "REPORT_LOST", badge, request, details=data.reason)
    db.commit()
    db.refresh(badge)
    return badge


@router.post("/{badge_id}/return", response_model=BadgeResponse)
def return_badge(badge_id: str, request: Request, db: Session = Depends(get_db)):
    """Mark a badge as physically returned."""
    badge = db.query(Badge).filter(Badge.id == badge_id).first()
    if not badge:
        raise HTTPException(status_code=404, detail="Badge not found")

    badge.status = BadgeStatus.RETURNED
    badge.person_id = None
    log_action(db, "RETURN", badge, request)
    db.commit()
    db.refresh(badge)
    return badge
