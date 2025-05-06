"""Person management endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Person

router = APIRouter()


class PersonCreate(BaseModel):
    personnel_nr: str = Field(..., min_length=1, max_length=50)
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    email: Optional[str] = None
    company: Optional[str] = None
    department: Optional[str] = None


class PersonUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    company: Optional[str] = None
    department: Optional[str] = None
    is_active: Optional[bool] = None


class PersonResponse(BaseModel):
    id: str
    personnel_nr: str
    first_name: str
    last_name: str
    email: Optional[str]
    company: Optional[str]
    department: Optional[str]
    is_active: bool
    created_at: object
    badge_count: int = 0

    class Config:
        from_attributes = True


@router.get("/", response_model=list[PersonResponse])
def list_persons(
    search: Optional[str] = None,
    company: Optional[str] = None,
    active_only: bool = True,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """List persons with optional search and filtering."""
    q = db.query(Person)
    if active_only:
        q = q.filter(Person.is_active == True)
    if company:
        q = q.filter(Person.company.ilike(f"%{company}%"))
    if search:
        pattern = f"%{search}%"
        q = q.filter(
            (Person.last_name.ilike(pattern))
            | (Person.first_name.ilike(pattern))
            | (Person.personnel_nr.ilike(pattern))
        )
    persons = q.order_by(Person.last_name).offset(skip).limit(limit).all()
    result = []
    for p in persons:
        resp = PersonResponse.model_validate(p)
        resp.badge_count = len(p.badges) if p.badges else 0
        result.append(resp)
    return result


@router.get("/{person_id}", response_model=PersonResponse)
def get_person(person_id: str, db: Session = Depends(get_db)):
    """Get a single person by ID."""
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")
    resp = PersonResponse.model_validate(person)
    resp.badge_count = len(person.badges) if person.badges else 0
    return resp


@router.post("/", response_model=PersonResponse, status_code=201)
def create_person(data: PersonCreate, db: Session = Depends(get_db)):
    """Create a new person record."""
    existing = db.query(Person).filter(Person.personnel_nr == data.personnel_nr).first()
    if existing:
        raise HTTPException(status_code=409, detail="Personnel number already exists")

    person = Person(**data.model_dump())
    db.add(person)
    db.commit()
    db.refresh(person)
    resp = PersonResponse.model_validate(person)
    resp.badge_count = 0
    return resp


@router.patch("/{person_id}", response_model=PersonResponse)
def update_person(person_id: str, data: PersonUpdate, db: Session = Depends(get_db)):
    """Update person details."""
    person = db.query(Person).filter(Person.id == person_id).first()
    if not person:
        raise HTTPException(status_code=404, detail="Person not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(person, field, value)

    db.commit()
    db.refresh(person)
    resp = PersonResponse.model_validate(person)
    resp.badge_count = len(person.badges) if person.badges else 0
    return resp
