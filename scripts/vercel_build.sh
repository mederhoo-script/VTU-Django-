#!/usr/bin/env bash
set -euo pipefail

# Preview builds must never alter a business's production database.
if [[ "${VERCEL_ENV:-}" != "production" ]]; then
  echo "Skipping Django migrations: this is not a Vercel Production deployment."
  exit 0
fi

required_vars=(DB_NAME DB_USER DB_PASSWORD DB_HOST)
missing_vars=()
for name in "${required_vars[@]}"; do
  if [[ -z "${!name:-}" ]]; then
    missing_vars+=("$name")
  fi
done

if (( ${#missing_vars[@]} > 0 )); then
  printf 'ERROR: Set these Vercel environment variables for this installation: %s\\n' "${missing_vars[*]}" >&2
  exit 1
fi

echo "Applying pending Django migrations to this installation's PostgreSQL database..."
python manage.py migrate --noinput
