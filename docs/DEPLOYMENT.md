# Deployment guide

## What runs where

| Container | Image | Role |
|---|---|---|
| `db` | `postgis/postgis:16-3.4` | PostgreSQL database (PostGIS is ready for parcel geometry) |
| `api` | built from `Dockerfile` | FastAPI service with Tesseract OCR (English and Hindi) |
| `web` | built from `web/Dockerfile` | React app served by nginx, which proxies `/api` to `api` |

Only the `web` port is published. Put a TLS-terminating reverse proxy or load balancer in front of it.

## First deployment

1. Install Docker Engine with the Compose plugin on a Linux host.
2. Copy the project to `/opt/landrecord`.
3. `cp .env.example .env` and set at least:
   - `POSTGRES_PASSWORD`: a long random value
   - `JWT_SECRET`: 48 or more random characters (`openssl rand -base64 48`)
   - `SEED_ADMIN_EMAIL` and `SEED_ADMIN_PASSWORD`: used once, on an empty database. Change the password after the first sign-in.
   - `CORS_ORIGINS`: your public https origin
   - `DEFAULT_STATE`: the state this deployment serves
   - `LRMIS_URL` and `LRMIS_API_KEY`, if the LRMS endpoint is available. Leave blank to write batches to the outbox.
4. `docker compose up -d --build`
5. Check `http://<host>:8080/api/v1/health` returns `{"status":"ok"}`.
6. Sign in, create the operator, reviewer and viewer accounts, then disable or change the seed admin password.

## Operations

- **Backups:** schedule `deploy/backup.sh` nightly. It dumps the database and archives the document store. Copy the output off the host and test a restore before go-live.
- **Logs:** `docker compose logs -f api`. Each upload, correction, decision and export is also in the audit trail.
- **Upgrades:** `git pull && docker compose up -d --build`. Tables are created on startup. Schema changes after v0.1 need an Alembic migration, which is not yet in place.

## Security checklist before production

- [ ] TLS on every public endpoint; HTTP redirected to HTTPS.
- [ ] `JWT_SECRET` and `POSTGRES_PASSWORD` set from a secrets store, not committed.
- [ ] Seed admin password changed; shared or default accounts removed.
- [ ] Database port not exposed outside the Docker network (the compose file does this by default).
- [ ] Document store and backups encrypted at rest.
- [ ] Access restricted to government networks or VPN where policy requires.
- [ ] Data protection and retention rules agreed with the department.
- [ ] Penetration test and security review completed.

## Known limits of this release

- **OCR:** images are read with Tesseract. Scanned PDFs without a text layer are rejected with a clear message; page rasterization is not yet wired in. Handwriting recognition needs a dedicated model and is not included.
- **Extraction:** rule-based, for labelled fields in English and Hindi. One record per document; multi-parcel registers need splitting first.
- **Learning loop:** corrections are logged in the audit trail with before and after values, ready for model training. The training pipeline is not yet built.
- **Integrations:** LRMS push is generic JSON over HTTP, because the LRMS API contract is not yet confirmed. DILRMP and cadastral GIS links need the agency's API specs.
- **Parcel geometry:** GeoJSON exports carry attributes only.
- **Accuracy metric:** shown on the dashboard as the share of human-reviewed records that needed no correction. It is a proxy, not a measured benchmark against ground truth.
