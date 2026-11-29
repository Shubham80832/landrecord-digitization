#!/usr/bin/env bash
# Nightly backup: PostgreSQL dump plus the document store, kept for BACKUP_RETENTION_DAYS.
# Run from the project root on the host, e.g. via cron: 30 1 * * * /opt/landrecord/deploy/backup.sh
set -euo pipefail
DEST="${BACKUP_DIR:-/var/backups/landrecord}"
KEEP_DAYS="${BACKUP_RETENTION_DAYS:-30}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$DEST"

docker compose exec -T db pg_dump -U landrecord -d landrecord --format=custom \
  > "$DEST/db-$STAMP.dump"
docker run --rm -v landrecord_documents:/src:ro -v "$DEST":/dst alpine \
  tar -czf "/dst/documents-$STAMP.tar.gz" -C /src .

find "$DEST" -name 'db-*.dump' -mtime +"$KEEP_DAYS" -delete
find "$DEST" -name 'documents-*.tar.gz' -mtime +"$KEEP_DAYS" -delete
echo "Backup written to $DEST at $STAMP"
