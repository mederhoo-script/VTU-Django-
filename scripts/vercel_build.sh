#!/usr/bin/env bash
set -euo pipefail

# Preview builds must never alter a business's production database.
if [[ "${VERCEL_ENV:-}" != "production" ]]; then
  echo "Skipping Django migrations: this is not a Vercel Production deployment."
  exit 0
fi

MIGRATION_DATABASE_URL="${DATABASE_MIGRATION_URL:-${DATABASE_URL:-}}"
if [[ -z "$MIGRATION_DATABASE_URL" ]]; then
  echo "ERROR: Set DATABASE_URL (and optionally DATABASE_MIGRATION_URL) for this installation."
  exit 1
fi

echo "Applying pending Django migrations to this installation's database..."
DATABASE_URL="$MIGRATION_DATABASE_URL" python manage.py migrate --noinput
