# 491-Airgent-Drone-Autonomy

QT Pyside6 Tutorials: https://doc.qt.io/qtforpython-6/tutorials/index.html#pyside6-tutorials

## What's in this branch (`simulator`)

| Path | What it is |
|---|---|
| `home.py`, `style.qss` | PySide6 desktop app (home and flight tabs) and its stylesheet |
| `database_single_entry_test.py` | Early SQLite test that inserts one drone entry |
| `sql/schema.sql` | PostgreSQL schema for the `airgent` database: 13 tables from SDD v1.3 (Figures 10 and 11). Re-running it drops and recreates the tables. |
| `sql/seed.sql` | Sample data: two SITL sessions, a three-gate course, a mission with two plan revisions |
| `sql/queries.sql` | Example queries: sessions, telemetry summary, events, gates vs. observed, mission results |
| `scripts/import_sim_run.py` | Imports one exported AI Grand Prix sim run into the database (insert only, tagged as mock data) |
| `scripts/db_roundtrip.py` | Saves a `flight_event` row from Python, then reads it back on a new connection |
| `scripts/airgent_db.py` | Shared connection settings: reads `DATABASE_URL` from `.env`, else uses the local `airgent` DB |
| `.env.example` | Template for `.env` (gitignored), which holds the Supabase connection string |
| `sim/ai-grand-prix/` | Elodin AI Grand Prix practice simulator. Not committed (gitignored); set it up locally as below. |
| `DEMO.md` | Step-by-step demo: dev setup rubric items, then the full sim → database pipeline |
| `VIDEO_DEMO.md` | Script for the 3–5 minute sim → database video |
| `postgres-language-server.jsonc` | Connection settings for the Postgres Language Server extension in Zed |

## Setup

### 1. Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install PySide6 pymavlink matplotlib "psycopg[binary]"
```

### 2. Database (shared, on Supabase)

The team database is PostgreSQL hosted on [Supabase](https://supabase.com), project `airgent`. Everyone uses the same database, so there is nothing to install or load.

1. Ask Lucas to invite you to the Supabase project (or for the database password).
2. Create your `.env` from the template and fill in the password:

   ```bash
   cp .env.example .env
   ```

   The URI is in the Supabase dashboard under **Connect** → **Session pooler**. Use the session pooler, not the direct connection, which is IPv6-only. `.env` is gitignored: never commit it or paste the password anywhere.
3. You need a `psql` client: `brew install libpq && brew link --force libpq` (or full `postgresql@17`).

The Python scripts read `DATABASE_URL` from `.env` automatically (see `scripts/airgent_db.py`). For `psql`, load it into the terminal first:

```bash
set -a; source .env; set +a
psql "$DATABASE_URL" -c '\dt'                  # expect 13 tables
psql "$DATABASE_URL" -f sql/queries.sql
```

You can also browse and query the data in the Supabase dashboard (Table Editor, SQL Editor).

`sql/schema.sql` drops and recreates every table, so only run it to rebuild the database on purpose (it deletes everyone's data). To rebuild: `psql "$DATABASE_URL" -f sql/schema.sql -f sql/seed.sql`.

**Local database instead:** without `DATABASE_URL`, the scripts fall back to a local database named `airgent` (`createdb airgent`, then load `sql/schema.sql` and `sql/seed.sql`). You can also pass `--dsn` to any script.

Check that saving and reading work:

```bash
.venv/bin/python scripts/db_roundtrip.py
```

### 3. Simulator (Elodin AI Grand Prix)

The sim lives at `sim/ai-grand-prix/` and is gitignored, so each member sets it up locally:

```bash
git clone https://github.com/elodin-sys/ai-grand-prix sim/ai-grand-prix
cd sim/ai-grand-prix
```

Then follow that repo's README to install the Elodin CLI, create its `.venv` with `uv`, and build Betaflight SITL.

Run a race, export it and import it:

```bash
cd sim/ai-grand-prix && source .venv/bin/activate && source ~/.cargo/env
elodin run sim/main.py        # Ctrl-C after the [RACE] line
elodin-db export betaflight_db000 --format csv --flatten --join -o dbs/betaflight_db000-csv
cd ../..
.venv/bin/python scripts/import_sim_run.py sim/ai-grand-prix/dbs/betaflight_db000-csv
```

Use the newest `betaflight_dbNNN` folder for your run. See [DEMO.md](DEMO.md) for the full walkthrough.
