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
| `sim/ai-grand-prix/` | Elodin AI Grand Prix practice simulator. Not committed (gitignored); set it up locally as below. |
| `DEMO.md` | Step-by-step demo: dev setup rubric items, then the full sim → database pipeline |
| `postgres-language-server.jsonc` | Connection settings for the Postgres Language Server extension in Zed |

## Setup

### 1. Python environment

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install PySide6 pymavlink matplotlib "psycopg[binary]"
```

### 2. Database (PostgreSQL 17)

```bash
brew install postgresql@17 && brew services start postgresql@17
createdb airgent
psql -d airgent -f sql/schema.sql
psql -d airgent -f sql/seed.sql
psql -d airgent -f sql/queries.sql
```

The scripts connect with `dbname=airgent` by default. To use another server, pass `--dsn "postgresql://user:pass@host:5432/airgent"` or set `AIRGENT_DSN`.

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
