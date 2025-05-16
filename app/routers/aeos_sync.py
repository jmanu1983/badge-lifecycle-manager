"""
AEOS Sync — Push badge lifecycle changes to the AEOS dbo.[import] table.

The AEOS import table is the standard bulk ingestion mechanism in Nedap AEOS.
When rows are inserted, the AEOS server processes them asynchronously to
create/update/block carriers.

Table: dbo.[import] (confirmed AEOS schema — 70 columns)

Key columns used by this module:
    import_function  (int)   — 9 = create/update person, 6 = block carrier
    carriertype      (int)   — 1 = employee, 2 = visitor, 5 = contractor
    personnelnr      (varchar(50))  — Unique personnel number
    lastname         (varchar(50))  — Last name
    initials         (varchar(40))  — First name / initials
    company          (varchar(50))  — Company name
    vendor_code      (varchar(50))  — Vendor/contractor code
    badgenumber      (varchar(32))  — Badge number
    badgetype        (varchar(25))  — Badge type name
    blocked          (int)          — 0 = active, 1 = blocked
    arrivaldatetime  (datetime)     — Arrival / valid from
    leavedatetime    (datetime)     — Leave / valid to
    validfrom        (datetime)     — Authorisation valid from
    validto          (datetime)     — Authorisation valid to
    disabled         (int)          — 0 = enabled, 1 = disabled
    email            (varchar(128)) — Email address
    template         (varchar(150)) — Authorisation template name
    entrancename     (varchar(150)) — Entrance name
    entrancegroupname(varchar(150)) — Entrance group name
    datetimeschedulename (varchar(50)) — Schedule name
    blockreason      (varchar(50))  — Block reason description

Reference: AEOS Technical Help → Import carriers with SQL commands
"""

import logging
from datetime import datetime
from typing import Optional

import pyodbc
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Badge, BadgeStatus, Person

router = APIRouter()
logger = logging.getLogger("aeos-sync")


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# AEOS import_function codes
IMPORT_FUNCTION_PERSON = 9   # Create or update a carrier/person
IMPORT_FUNCTION_BLOCK = 6    # Block a carrier

# AEOS carriertype codes
CARRIER_TYPE_EMPLOYEE = 1
CARRIER_TYPE_VISITOR = 2
CARRIER_TYPE_CONTRACTOR = 5

# Default carrier type — configurable
DEFAULT_CARRIER_TYPE = int(
    __import__("os").getenv("AEOS_DEFAULT_CARRIER_TYPE", str(CARRIER_TYPE_EMPLOYEE))
)


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class AeosSyncRequest(BaseModel):
    """Request to sync a badge to AEOS via the import table."""
    badge_id: str = Field(..., description="Badge Lifecycle Manager badge ID")
    template: Optional[str] = Field(None, description="AEOS authorisation template name")
    entrancegroupname: Optional[str] = Field(None, description="AEOS entrance group name")
    carriertype: int = Field(DEFAULT_CARRIER_TYPE, description="AEOS carrier type (1=employee, 2=visitor, 5=contractor)")


class AeosSyncResponse(BaseModel):
    """Response from AEOS sync operation."""
    status: str
    import_function: int
    personnelnr: str
    badgenumber: str
    message: str


# ---------------------------------------------------------------------------
# Direct SQL insert into dbo.[import]
# ---------------------------------------------------------------------------

def _get_aeos_connection() -> pyodbc.Connection:
    """Create a direct pyodbc connection to the AEOS database."""
    aeos_server = __import__("os").getenv("AEOS_DB_SERVER", settings.DB_SERVER)
    aeos_db = __import__("os").getenv("AEOS_DB_NAME", "aeosdb")
    trusted = settings.DB_TRUSTED

    if trusted:
        conn_str = (
            f"DRIVER={settings.DB_DRIVER};"
            f"SERVER={aeos_server};"
            f"DATABASE={aeos_db};"
            f"Trusted_Connection=yes;"
            f"TrustServerCertificate=yes;"
        )
    else:
        conn_str = (
            f"DRIVER={settings.DB_DRIVER};"
            f"SERVER={aeos_server};"
            f"DATABASE={aeos_db};"
            f"UID={settings.DB_USER};"
            f"PWD={settings.DB_PASSWORD};"
            f"TrustServerCertificate=yes;"
        )
    return pyodbc.connect(conn_str, timeout=10)


INSERT_PERSON_SQL = """
INSERT INTO dbo.[import] (
    import_function,
    carriertype,
    personnelnr,
    lastname,
    initials,
    company,
    email,
    badgenumber,
    badgetype,
    blocked,
    arrivaldatetime,
    leavedatetime,
    validfrom,
    validto,
    template,
    entrancegroupname,
    disabled
)
VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0);
"""

INSERT_BLOCK_SQL = """
INSERT INTO dbo.[import] (
    import_function,
    carriertype,
    personnelnr,
    badgenumber,
    blocked,
    blockreason,
    disabled
)
VALUES (?, ?, ?, ?, 1, ?, 0);
"""


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/push", response_model=AeosSyncResponse)
def sync_badge_to_aeos(data: AeosSyncRequest, db: Session = Depends(get_db)):
    """
    Push a badge to the AEOS dbo.[import] table.

    If the badge is ACTIVE → insert with import_function=9 (create/update person).
    If the badge is REVOKED/LOST/SUSPENDED → insert with import_function=6 (block).
    """
    badge = db.query(Badge).filter(Badge.id == data.badge_id).first()
    if not badge:
        raise HTTPException(status_code=404, detail="Badge not found")

    person = db.query(Person).filter(Person.id == badge.person_id).first() if badge.person_id else None

    try:
        conn = _get_aeos_connection()
        cursor = conn.cursor()

        if badge.status == BadgeStatus.ACTIVE:
            # import_function = 9 → create/update person in AEOS
            cursor.execute(INSERT_PERSON_SQL, (
                IMPORT_FUNCTION_PERSON,                        # import_function
                data.carriertype,                              # carriertype
                person.personnel_nr if person else "",         # personnelnr
                person.last_name if person else "",            # lastname
                person.first_name if person else "",           # initials
                person.company if person else "",              # company
                person.email if person else "",                # email
                badge.badge_number,                            # badgenumber
                badge.badge_type or "",                        # badgetype
                0,                                             # blocked
                badge.valid_from,                              # arrivaldatetime
                badge.valid_to,                                # leavedatetime
                badge.valid_from,                              # validfrom
                badge.valid_to,                                # validto
                data.template or "",                           # template
                data.entrancegroupname or "",                  # entrancegroupname
            ))
            conn.commit()
            conn.close()

            return AeosSyncResponse(
                status="pushed",
                import_function=IMPORT_FUNCTION_PERSON,
                personnelnr=person.personnel_nr if person else "",
                badgenumber=badge.badge_number,
                message=f"Badge {badge.badge_number} synced to AEOS dbo.[import] (function=9, carriertype={data.carriertype})",
            )

        elif badge.status in (BadgeStatus.REVOKED, BadgeStatus.LOST, BadgeStatus.SUSPENDED):
            # import_function = 6 → block carrier in AEOS
            cursor.execute(INSERT_BLOCK_SQL, (
                IMPORT_FUNCTION_BLOCK,                         # import_function
                data.carriertype,                              # carriertype
                person.personnel_nr if person else "",         # personnelnr
                badge.badge_number,                            # badgenumber
                badge.revoke_reason or f"Blocked via API ({badge.status.value})",  # blockreason
            ))
            conn.commit()
            conn.close()

            return AeosSyncResponse(
                status="blocked",
                import_function=IMPORT_FUNCTION_BLOCK,
                personnelnr=person.personnel_nr if person else "",
                badgenumber=badge.badge_number,
                message=f"Badge {badge.badge_number} blocked in AEOS dbo.[import] (function=6)",
            )

        else:
            raise HTTPException(
                status_code=400,
                detail=f"Badge in {badge.status.value} state cannot be synced to AEOS. "
                       f"Sync is available for ACTIVE (function=9) or REVOKED/LOST/SUSPENDED (function=6).",
            )

    except pyodbc.Error as exc:
        logger.error("AEOS sync failed for badge %s: %s", badge.badge_number, exc)
        raise HTTPException(status_code=502, detail=f"AEOS database error: {exc}")


@router.get("/import-table-schema")
def get_import_table_schema():
    """
    Return the full AEOS dbo.[import] table column definitions.

    Useful for debugging and verifying the AEOS import table structure.
    Columns documented from AEOS Technical Help.
    """
    return {
        "table": "dbo.[import]",
        "database": "aeosdb",
        "description": "AEOS bulk import queue — rows are processed asynchronously by the AEOS server",
        "import_function_codes": {
            9: "Create / update person (carrier)",
            6: "Block carrier",
        },
        "carriertype_codes": {
            1: "Employee",
            2: "Visitor",
            5: "Contractor",
        },
        "columns": [
            {"name": "id", "type": "int", "description": "Auto-increment primary key"},
            {"name": "import_function", "type": "int", "description": "9=person, 6=block"},
            {"name": "carriertype", "type": "int", "description": "1=employee, 2=visitor, 5=contractor"},
            {"name": "lastname", "type": "varchar(50)", "description": "Last name"},
            {"name": "initials", "type": "varchar(40)", "description": "First name / initials"},
            {"name": "middlename", "type": "varchar(25)", "description": "Middle name"},
            {"name": "personnelnr", "type": "varchar(50)", "description": "Unique personnel number"},
            {"name": "company", "type": "varchar(50)", "description": "Company name"},
            {"name": "vendor_code", "type": "varchar(50)", "description": "Vendor code"},
            {"name": "badgenumber", "type": "varchar(32)", "description": "Badge number"},
            {"name": "badgetype", "type": "varchar(25)", "description": "Badge type name"},
            {"name": "blocked", "type": "int", "description": "0=active, 1=blocked"},
            {"name": "blockreason", "type": "varchar(50)", "description": "Block reason"},
            {"name": "arrivaldatetime", "type": "datetime", "description": "Arrival date/time"},
            {"name": "leavedatetime", "type": "datetime", "description": "Leave date/time"},
            {"name": "validfrom", "type": "datetime", "description": "Authorisation valid from"},
            {"name": "validto", "type": "datetime", "description": "Authorisation valid to"},
            {"name": "email", "type": "varchar(128)", "description": "Email address"},
            {"name": "template", "type": "varchar(150)", "description": "Authorisation template"},
            {"name": "entrancename", "type": "varchar(150)", "description": "Entrance name"},
            {"name": "entrancegroupname", "type": "varchar(150)", "description": "Entrance group"},
            {"name": "datetimeschedulename", "type": "varchar(50)", "description": "Schedule name"},
            {"name": "disabled", "type": "int", "description": "0=enabled, 1=disabled"},
            {"name": "status", "type": "varchar(1000)", "description": "Processing status (set by AEOS)"},
            {"name": "errorcode", "type": "varchar(10)", "description": "Error code (set by AEOS)"},
            {"name": "timestamp", "type": "datetime", "description": "Processing timestamp (set by AEOS)"},
        ],
    }
