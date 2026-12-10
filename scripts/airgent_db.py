"""Shared database connection settings for the Airgent scripts.

The scripts connect to whatever DATABASE_URL points at. Look-up order:

  1. --dsn on the command line (handled by each script)
  2. DATABASE_URL in the environment
  3. DATABASE_URL in the repo's .env file (gitignored, holds the Supabase password)
  4. AIRGENT_DSN in the environment (older name, still honoured)
  5. "dbname=airgent", the local PostgreSQL database

Copy .env.example to .env and put the team's Supabase session pooler URI in it.
"""

import os
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LOCAL_DSN = "dbname=airgent"


def load_dotenv(path=REPO_ROOT / ".env"):
    """Read KEY=value lines from .env into os.environ without overriding existing values."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().removeprefix("export ").strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def default_dsn():
    load_dotenv()
    dsn = os.environ.get("DATABASE_URL") or os.environ.get("AIRGENT_DSN") or LOCAL_DSN
    # Supabase only accepts encrypted connections.
    if "supabase.com" in dsn and "sslmode=" not in dsn:
        dsn += ("&" if "?" in dsn else "?") + "sslmode=require"
    return dsn


def redact(dsn):
    """Hide the password so a DSN is safe to print."""
    return re.sub(r"(://[^:/@]+:)[^@]+@", r"\1****@", dsn)
