#!/usr/bin/env bash
# ETHIOAGRI INTELLIGENCE — PostgreSQL restore script.
#
# Usage (from the repository root):
#   ./deploy/scripts/restore.sh deploy/scripts/backups/ethioagri_YYYYmmdd_HHMMSS.sql.gz
#
# WARNING: this drops and recreates objects in the target database.

set -euo pipefail

if [[ $# -ne 1 ]]; then
  echo "Usage: $0 <backup.sql.gz>" >&2
  exit 1
fi

BACKUP_FILE="$1"
COMPOSE_FILE="${COMPOSE_FILE:-docker-compose.prod.yml}"
POSTGRES_USER="${POSTGRES_USER:-ethioagri}"
POSTGRES_DB="${POSTGRES_DB:-ethioagri_db}"

if [[ ! -f "${BACKUP_FILE}" ]]; then
  echo "ERROR: file not found: ${BACKUP_FILE}" >&2
  exit 1
fi

echo "==> This will overwrite database '${POSTGRES_DB}'."
read -r -p "Type 'yes' to continue: " CONFIRM
[[ "${CONFIRM}" == "yes" ]] || { echo "Aborted."; exit 1; }

echo "==> Restoring ${BACKUP_FILE}"
gunzip -c "${BACKUP_FILE}" | docker compose -f "${COMPOSE_FILE}" exec -T postgres \
  psql -v ON_ERROR_STOP=1 -U "${POSTGRES_USER}" -d "${POSTGRES_DB}"

echo "==> Restore complete. Validate the application, then clear caches if needed."
