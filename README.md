# Badge Lifecycle Manager

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-2019+-CC2927?logo=microsoftsqlserver&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red)
![License](https://img.shields.io/badge/License-MIT-yellow)

**API RESTful** pour la gestion du cycle de vie complet des badges de contrôle d'accès — du provisionnement à l'attribution, la suspension, la révocation et le retour. Construit avec FastAPI, SQLAlchemy et SQL Server.

## Cycle de vie du badge

```
 PROVISIONNEMENT ──► ATTRIBUTION ──► ACTIF
                                       │
                           ┌───────────┼────────────┐
                           ▼           ▼            ▼
                      SUSPENSION   RÉVOCATION   SIGNALÉ PERDU
                           │           │            │
                           ▼           │            │
                     RÉACTIVATION      │            │
                           │           │            │
                           └───────────┼────────────┘
                                       ▼
                                    RETOURNÉ ──► (réattribuable)
```

## Fonctionnalités

- **CRUD complet** — Provisionnement, attribution, suspension, réactivation, révocation, signalement perte, retour
- **Règles métier** — Nombre max de badges par personne, fenêtres de validité, machine à états stricte
- **Piste d'audit immuable** — Chaque action est enregistrée avec horodatage, opérateur et IP
- **Recherche & filtrage** — Requêtes badges par statut/personne ; recherche personnes par nom/entreprise
- **Documentation Swagger auto** — Documentation API interactive sur `/docs`
- **Backend SQL Server** — Prêt pour la production avec SQLAlchemy ORM + pyodbc

## Stack technique

| Composant | Technologie |
|-----------|------------|
| Framework | FastAPI 0.110+ |
| ORM | SQLAlchemy 2.0 |
| Base de données | SQL Server 2019+ (pyodbc) |
| Validation | Pydantic v2 |
| Serveur | Uvicorn (ASGI) |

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

Modifier `.env` avec votre connexion SQL Server.

## Utilisation

```bash
uvicorn app.main:app --reload
```

Ouvrir http://localhost:8000/docs pour l'interface Swagger interactive.

### Exemples d'API

```bash
# Provisionner un nouveau badge
curl -X POST http://localhost:8000/api/badges/ \
  -H "Content-Type: application/json" \
  -d '{"badge_number": "B-2026-001", "badge_type": "DESFire EV2"}'

# Attribuer un badge à une personne
curl -X POST http://localhost:8000/api/badges/{badge_id}/assign \
  -H "Content-Type: application/json" \
  -d '{"person_id": "..."}'

# Suspendre un badge
curl -X POST http://localhost:8000/api/badges/{badge_id}/suspend \
  -d '{"reason": "Enquête de sécurité"}'

# Consulter la piste d'audit
curl http://localhost:8000/api/audit/?hours=24
```

## Points d'accès API

### Badges
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/badges/` | Lister les badges (filtrer par statut, personne) |
| `POST` | `/api/badges/` | Provisionner un nouveau badge |
| `GET` | `/api/badges/{id}` | Détails d'un badge |
| `POST` | `/api/badges/{id}/assign` | Attribuer à une personne |
| `POST` | `/api/badges/{id}/suspend` | Suspendre temporairement |
| `POST` | `/api/badges/{id}/reactivate` | Réactiver un badge suspendu |
| `POST` | `/api/badges/{id}/revoke` | Révoquer définitivement |
| `POST` | `/api/badges/{id}/report-lost` | Signaler comme perdu |
| `POST` | `/api/badges/{id}/return` | Marquer comme retourné |

### Personnes
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/persons/` | Lister/rechercher des personnes |
| `POST` | `/api/persons/` | Créer une personne |
| `GET` | `/api/persons/{id}` | Détails d'une personne |
| `PATCH` | `/api/persons/{id}` | Modifier une personne |

### Audit
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `GET` | `/api/audit/` | Consulter la piste d'audit |
| `GET` | `/api/audit/stats` | Statistiques des actions |

## Structure du projet

```
badge-lifecycle-manager/
├── app/
│   ├── main.py             # Application FastAPI
│   ├── config.py           # Configuration environnement
│   ├── database.py         # Engine SQLAlchemy + session
│   ├── models/
│   │   ├── badge.py        # Modèle badge + états du cycle de vie
│   │   ├── person.py       # Modèle personne
│   │   └── audit_log.py    # Journal d'audit immuable
│   └── routers/
│       ├── badges.py       # CRUD badges + endpoints cycle de vie
│       ├── persons.py      # Gestion des personnes
│       └── audit.py        # Requêtes piste d'audit
├── tests/
├── .env.example
├── requirements.txt
└── README.md
```

## Licence

Ce projet est sous licence MIT.
