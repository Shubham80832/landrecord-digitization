# Land Records Register: digitization and validation platform

Converts legacy land records (scanned PDFs, images, text-layer PDFs) into structured,
validated data. Low-confidence or failing records go to a review queue. Approved records
are exported to the land records system and to GIS.

## Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, PostgreSQL/PostGIS (SQLite for local development), Tesseract OCR
- **Frontend:** React 18, TypeScript, Vite, React Router
- **Deployment:** Docker Compose (db, api, web/nginx), GitHub Actions CI

## Repository layout

```
src/landrecord/
  api/            FastAPI app and routes (auth, users, documents, records, dashboard, exports, audit)
  auth/           Role-based access control
  core/           Database, ORM models, security, audit log, first-run admin
  pipeline/       ingest → OCR → extraction → validation → confidence routing
  integration/    LRMS push and GeoJSON export
  schema.py       Pydantic models
web/
  src/pages/      Overview, documents, records, review, audit, users, sign-in
  src/components/ Layout, status badges
deploy/           nginx config, backup script
docs/             Scope and deployment guide
tests/            API workflow, extraction, validation, OCR tests
data/master/      Master village lists used for validation
```

## Run locally

Requirements: Python 3.10+, Node 20+. For image OCR, also install the `tesseract` binary with the English and Hindi language packs.

```bash
make install                # Python venv + package, and npm packages
make test                   # backend tests (26 cases)
cp .env.example .env        # optional for local dev; defaults are set
make api                    # API on http://127.0.0.1:8000  (docs at /api/docs)
make web                    # UI on http://localhost:5173
```

The first start creates the admin account from `SEED_ADMIN_EMAIL` and `SEED_ADMIN_PASSWORD`.
Development defaults are `admin@example.gov.in` / `change-me-now`. Change them before any shared use.

## Deploy

```bash
cp .env.example .env        # set POSTGRES_PASSWORD, JWT_SECRET, SEED_ADMIN_PASSWORD, CORS_ORIGINS
docker compose up -d --build
```

The app is served on port 8080. See `docs/DEPLOYMENT.md` for the full checklist, backups and known limits.

## Roles

| Role | Can do |
|---|---|
| admin | Everything, including user management and exports |
| operator | Upload documents, correct records, run exports |
| reviewer | Correct records, approve or reject, read audit trail |
| viewer | Read records and the overview |

Reviewers and viewers can be limited to one district. They then see only that district's records.
