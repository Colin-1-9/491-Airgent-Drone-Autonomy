#!/usr/bin/env bash
# Run psql against the team's shared database (DATABASE_URL in .env, the Supabase project).
#
#   scripts/db.sh                        # interactive psql shell
#   scripts/db.sh -c '\dt'               # one command
#   scripts/db.sh -f sql/queries.sql     # a SQL file
#
# Works from any folder and any terminal: it loads .env itself, so there is no
# need to `source .env` first. Without .env it uses the local "airgent" database.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
if [[ -f "$ROOT/.env" ]]; then
    set -a; source "$ROOT/.env"; set +a
fi
DSN="${DATABASE_URL:-dbname=airgent}"

# Find psql: PATH first, then the usual Homebrew locations.
if ! command -v psql >/dev/null 2>&1; then
    for dir in /opt/homebrew/opt/postgresql@17/bin /opt/homebrew/opt/libpq/bin \
               /usr/local/opt/postgresql@17/bin /usr/local/opt/libpq/bin; do
        [[ -x "$dir/psql" ]] && PATH="$dir:$PATH" && break
    done
fi
command -v psql >/dev/null 2>&1 || { echo "psql not found. Install it with: brew install libpq" >&2; exit 1; }

cd "$ROOT"
exec psql "$DSN" -X -v ON_ERROR_STOP=1 "$@"
