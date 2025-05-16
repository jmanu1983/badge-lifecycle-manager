# Badge Lifecycle Manager

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?logo=fastapi&logoColor=white)
![SQL Server](https://img.shields.io/badge/SQL%20Server-2019+-CC2927?logo=microsoftsqlserver&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-red)
![License](https://img.shields.io/badge/License-MIT-yellow)

**API RESTful** pour la gestion du cycle de vie complet des badges de contrôle d'accès — du provisionnement à l'attribution, la suspension, la révocation et le retour. Inclut une synchronisation directe avec la table `dbo.[import]` de Nedap AEOS.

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
- **Synchronisation AEOS** — Push vers `dbo.[import]` avec les vrais codes AEOS (`import_function`, `carriertype`, `badgenumber`, `personnelnr`…)
- **Recherche & filtrage** — Requêtes badges par statut/personne ; recherche personnes par nom/entreprise
- **Documentation Swagger auto** — Documentation API interactive sur `/docs`
- **Backend SQL Server** — Prêt pour la production avec SQLAlchemy ORM + pyodbc

## Intégration AEOS — Table `dbo.[import]`

Le module de synchronisation écrit directement dans la table d'import AEOS, qui est la méthode standard d'ingestion en masse dans Nedap AEOS :

| Action | `import_function` | `blocked` | Description |
|--------|-------------------|-----------|-------------|
| Badge ACTIF → AEOS | `9` | `0` | Crée/met à jour le porteur avec `personnelnr`, `lastname`, `initials`, `badgenumber`, `template`, `validfrom`/`validto` |
| Badge RÉVOQUÉ/PERDU/SUSPENDU → AEOS | `6` | `1` | Bloque le porteur avec `personnelnr`, `badgenumber`, `blockreason` |

### Codes `carriertype` AEOS

| Code | Type |
|------|------|
| `1` | Employé |
| `2` | Visiteur |
| `5` | Prestataire |

### Colonnes `dbo.[import]` utilisées

```
import_function, carriertype, personnelnr, lastname, initials,
company, email, badgenumber, badgetype, blocked, blockreason,
arrivaldatetime, leavedatetime, validfrom, validto,
template, entrancegroupname, disabled
```

> La table complète contient 70 colonnes. Seules les colonnes nécessaires au cycle de vie des badges sont renseignées.

## Stack technique

| Composant | Technologie |
|-----------|------------|
| Framework | FastAPI 0.110+ |
| ORM | SQLAlchemy 2.0 |
| Base de données | SQL Server 2019+ (pyodbc) |
| AEOS sync | pyodbc direct vers `dbo.[import]` |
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

```ini
# Base locale (badge-manager)
DB_SERVER=votre-serveur-sql
DB_NAME=badge_manager
DB_USER=votre_utilisateur
DB_PASSWORD=votre_mot_de_passe

# AEOS (synchronisation import)
AEOS_DB_SERVER=votre-serveur-aeos
AEOS_DB_NAME=aeosdb
AEOS_DEFAULT_CARRIER_TYPE=1
```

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

# Synchroniser un badge vers AEOS dbo.[import]
curl -X POST http://localhost:8000/api/aeos/push \
  -H "Content-Type: application/json" \
  -d '{"badge_id": "...", "template": "Standard Employee", "carriertype": 1}'

# Consulter le schéma dbo.[import]
curl http://localhost:8000/api/aeos/import-table-schema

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

### AEOS Sync
| Méthode | Endpoint | Description |
|---------|----------|-------------|
| `POST` | `/api/aeos/push` | Synchroniser un badge vers `dbo.[import]` |
| `GET` | `/api/aeos/import-table-schema` | Schéma de la table `dbo.[import]` |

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
│       ├── audit.py        # Requêtes piste d'audit
│       └── aeos_sync.py    # Synchronisation vers dbo.[import] AEOS
├── tests/
├── .env.example
├── requirements.txt
└── README.md
```

## Licence

Ce projet est sous licence MIT.
