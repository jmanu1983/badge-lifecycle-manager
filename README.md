# Badge Lifecycle Manager

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-2019+-CC2927?logo=microsoftsqlserver&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red)
![License](https://img.shields.io/badge/License-MIT-yellow)

A **RESTful API** for managing the full lifecycle of access control badges — from provisioning through assignment, suspension, revocation, and return. Built with FastAPI, SQLAlchemy, and SQL Server.

## Badge Lifecycle

```
 PROVISION ──► ASSIGN ──► ACTIVE
                              │
                    ┌─────────┼──────────┐
                    ▼         ▼          ▼
               SUSPEND    REVOKE    REPORT LOST
                    │         │          │
                    ▼         │          │
              REACTIVATE      │          │
                    │         │          │
                    └─────────┼──────────┘
                              ▼
                           RETURN ──► (re-assignable)
```

## Features

- **Full CRUD** — Provision, assign, suspend, reactivate, revoke, report lost, return
- **Business Rules** — Max badges per person, validity windows, state machine enforcement
- **Immutable Audit Log** — Every action is recorded with timestamp, operator, and IP
- **Search & Filter** — Query badges by status, person; search persons by name/company
- **Auto Swagger Docs** — Interactive API documentation at `/docs`
- **SQL Server Backend** — Production-ready with SQLAlchemy ORM + pyodbc

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Framework | FastAPI 0.110+ |
| ORM | SQLAlchemy 2.0 |
| Database | SQL Server 2019+ (pyodbc) |
| Validation | Pydantic v2 |
| Server | Uvicorn (ASGI) |

## Installation

```bash
git clone https://github.com/jmanu1983/badge-lifecycle-manager.git
cd badge-lifecycle-manager

python -m venv .venv
.venv\Scripts\activate

pip install -r requirements.txt
```

## Configuration

```bash
cp .env.example .env
```

Edit `.env` with your SQL Server connection.

## Usage

```bash
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs for the interactive Swagger UI.

### API Examples

```bash
# Provision a new badge
curl -X POST http://localhost:8000/api/badges/ \
  -H "Content-Type: application/json" \
  -d '{"badge_number": "B-2026-001", "badge_type": "DESFire EV2"}'

# Assign badge to a person
curl -X POST http://localhost:8000/api/badges/{badge_id}/assign \
  -H "Content-Type: application/json" \
  -d '{"person_id": "..."}'

# Suspend a badge
curl -X POST http://localhost:8000/api/badges/{badge_id}/suspend \
  -d '{"reason": "Security investigation"}'

# View audit trail
curl http://localhost:8000/api/audit/?hours=24
```

## API Endpoints

### Badges
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/badges/` | List badges (filter by status, person) |
| `POST` | `/api/badges/` | Provision a new badge |
| `GET` | `/api/badges/{id}` | Get badge details |
| `POST` | `/api/badges/{id}/assign` | Assign to a person |
| `POST` | `/api/badges/{id}/suspend` | Temporarily suspend |
| `POST` | `/api/badges/{id}/reactivate` | Reactivate suspended badge |
| `POST` | `/api/badges/{id}/revoke` | Permanently revoke |
| `POST` | `/api/badges/{id}/report-lost` | Report as lost |
| `POST` | `/api/badges/{id}/return` | Mark as returned |

### Persons
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/persons/` | List/search persons |
| `POST` | `/api/persons/` | Create person |
| `GET` | `/api/persons/{id}` | Get person details |
| `PATCH` | `/api/persons/{id}` | Update person |

### Audit
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/audit/` | Query audit trail |
| `GET` | `/api/audit/stats` | Action statistics |

## Project Structure

```
badge-lifecycle-manager/
├── app/
│   ├── main.py             # FastAPI application
│   ├── config.py           # Environment configuration
│   ├── database.py         # SQLAlchemy engine + session
│   ├── models/
│   │   ├── badge.py        # Badge model + lifecycle states
│   │   ├── person.py       # Person model
│   │   └── audit_log.py    # Immutable audit log
│   └── routers/
│       ├── badges.py       # Badge CRUD + lifecycle endpoints
│       ├── persons.py      # Person management
│       └── audit.py        # Audit trail queries
├── tests/
├── .env.example
├── requirements.txt
└── README.md
```

## License

This project is licensed under the MIT License.
