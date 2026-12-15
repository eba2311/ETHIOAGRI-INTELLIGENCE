#!/usr/bin/env bash
# ETHIOAGRI INTELLIGENCE — PostgreSQL backup script.
#
# Usage (from the repository root):
#   ./deploy/scripts/backup.sh
#
# Environment overrides:
#   COMPOSE_FILE (default: docker-compose.prod.yml)
#   POSTGRES_USER, POSTGRES_DB, BACKUP_DIR, RETENTION_DAYS

set -euo pipefail

COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"
POSTGRES_USER="${POSTGRES_USER:-ethioagri}"
POSTGRES_DB="${POSTGRES_DB:-ethioagri_db}"
BACKUP_DIR="${BACKUP_DIR:-deploy/scripts/backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

mkdir -p "${BACKUP_DIR}"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUTPUT="${BACKUP_DIR}/ethioagri_${STAMP}.sql.gz"

echo "==> Backing up ${POSTGRES_DB} to ${OUTPUT}"
docker compose -f "${COMPOSE_FILE}" exec -T postgres \
  pg_dump -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" --clean --if-exists \
  | gzip -9 > "${OUTPUT}"

if [[ ! -s "${OUTPUT}" ]]; then
  echo "ERROR: backup file is empty" >&2
  rm -f "${OUTPUT}"
  exit 1
fi

echo "==> Verifying archive"
gzip -t "${OUTPUT}"

echo "==> Pruning backups older than ${RETENTION_DAYS} days"
find "${BACKUP_DIR}" -name 'ethioagri_*.sql.gz' -mtime "+${RETENTION_DAYS}" -delete

echo "==> Backup complete: ${OUTPUT} ($(du -h "${OUTPUT}" | cut -f1))"
