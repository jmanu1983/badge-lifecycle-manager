"""Audit log query endpoints (read-only)."""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog

router = APIRouter()


class AuditResponse(BaseModel):
    id: str
    timestamp: datetime
    action: str
    badge_id: Optional[str]
    badge_number: Optional[str]
    person_id: Optional[str]
    personnel_nr: Optional[str]
    operator: Optional[str]
    details: Optional[str]
    ip_address: Optional[str]

    class Config:
        from_attributes = True


@router.get("/", response_model=list[AuditResponse])
def list_audit_logs(
    badge_id: Optional[str] = None,
    person_id: Optional[str] = None,
    action: Optional[str] = None,
    hours: int = Query(24, ge=1, le=720),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    """Query the audit trail with filtering."""
    since = datetime.utcnow() - timedelta(hours=hours)
    q = db.query(AuditLog).filter(AuditLog.timestamp >= since)

    if badge_id:
        q = q.filter(AuditLog.badge_id == badge_id)
    if person_id:
        q = q.filter(AuditLog.person_id == person_id)
    if action:
        q = q.filter(AuditLog.action == action.upper())

    return q.order_by(AuditLog.timestamp.desc()).offset(skip).limit(limit).all()


@router.get("/stats")
def audit_stats(hours: int = Query(24, ge=1, le=720), db: Session = Depends(get_db)):
    """Get summary statistics of audit actions."""
    since = datetime.utcnow() - timedelta(hours=hours)
    logs = db.query(AuditLog).filter(AuditLog.timestamp >= since).all()

    stats = {}
    for log in logs:
        stats[log.action] = stats.get(log.action, 0) + 1

    return {
        "period_hours": hours,
        "total_actions": len(logs),
        "breakdown": stats,
    }
