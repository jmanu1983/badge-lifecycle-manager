"""
Badge Lifecycle Manager — FastAPI Application

A RESTful API for managing the full lifecycle of access control badges:
provisioning, assignment, suspension, revocation, and audit logging.
Integrates with SQL Server as the backend store.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import engine, create_tables
from app.routers import badges, persons, audit


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database tables on startup."""
    create_tables()
    yield


app = FastAPI(
    title="Badge Lifecycle Manager",
    description=(
        "RESTful API for managing access control badge lifecycles: "
        "provisioning, assignment, suspension, revocation, and auditing."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(badges.router, prefix="/api/badges", tags=["Badges"])
app.include_router(persons.router, prefix="/api/persons", tags=["Persons"])
app.include_router(audit.router, prefix="/api/audit", tags=["Audit"])


@app.get("/", tags=["Health"])
def root():
    """Health check endpoint."""
    return {"status": "ok", "service": "Badge Lifecycle Manager"}
