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
| `scripts/db.sh` | Runs `psql` on the team database; loads `.env` itself (`scripts/db.sh -f sql/queries.sql`) |
| `scripts/sim_pipeline.sh` | One command: run a sim race, export it, import it, show the database before and after |
| `sql/counts.sql`, `sql/latest_session.sql` | Row counts per table, and the newest flight session with its events |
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

The Python scripts read `DATABASE_URL` from `.env` automatically (see `scripts/airgent_db.py`). For SQL, use `scripts/db.sh`, which loads `.env` and runs `psql`:

```bash
scripts/db.sh -c '\dt'                         # expect 13 tables
scripts/db.sh -f sql/queries.sql
```

You can also browse and query the data in the Supabase dashboard (Table Editor, SQL Editor).

`sql/schema.sql` drops and recreates every table, so only run it to rebuild the database on purpose (it deletes everyone's data). To rebuild: `scripts/db.sh -f sql/schema.sql -f sql/seed.sql`.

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
scripts/sim_pipeline.sh --headless   # or without --headless to watch it in the 3D editor
```

It finds the newest `betaflight_dbNNN` run by itself. See [DEMO.md](DEMO.md) for the full walkthrough.

## Database reference

The class demo script is [DEMO.md](DEMO.md). Details behind it:

### How teammates connect

1. Lucas invites teammates to the Supabase organization: **Organization settings → Team → Invite member**, role **Developer**. Then they can see the dashboard and copy the URI from **Connect → Session pooler**.
2. Lucas sends them the database password privately, never in the repo or the group chat.
3. They run `cp .env.example .env`, put the password into `DATABASE_URL`, and run `.venv/bin/python scripts/db_roundtrip.py`. `match: YES` means they're on the shared database, and their username shows in the `written_by` column next to the others.

### Viewing the database

The team database is the `airgent` project on Supabase (PostgreSQL 17). Inside Supabase the database itself is called `postgres`; the tables are in its `public` schema.

- **Supabase dashboard**: **Table Editor** to browse rows, **SQL Editor** to run queries.
- **Terminal**: `scripts/db.sh` opens a psql shell. Inside it: `\dt` lists tables, `\d telemetry_sample` shows columns, `\x` switches to a vertical layout, `\q` quits.
- **A GUI** (TablePlus, Postico, pgAdmin or DBeaver, e.g. `brew install --cask tableplus`): paste the `DATABASE_URL` from `.env` as the connection URL, or enter host `aws-0-us-east-2.pooler.supabase.com`, port `5432`, user `postgres.yciwissgtiwfeuebhmcc`, the database password, database **`postgres`**, SSL required.

The sim rows have "(SIM)" in the drone or course name.

### Troubleshooting

- **`database "lucas" does not exist`**: plain `psql` went to the local Postgres. Use `scripts/db.sh`.
- **`password authentication failed`**: the password in `.env` is missing or wrong. It goes inside the `DATABASE_URL` line, in place of `YOUR_PASSWORD`.
- **"connection refused" or "network unreachable"**: use the **Session pooler** URI from Supabase, not the direct connection, which is IPv6-only on the free plan.
- **`io port 2240 is already in use`**: an old simulator is still running. Run `pkill -f 'elodin render-server'; pkill -f 'sim/main.py'; pkill -f betaflight_SITL`.
- **The race isn't in the database**: the simulator doesn't write to Postgres by itself. It shows up after step 4 of `sim_pipeline.sh` (or `import_sim_run.py`). Refresh the Table Editor.
- **`elodin` not found**: run `source ~/.cargo/env`, or see "Simulator" above.
- **`.env` shows up in `git status`**: you're on a branch without our `.gitignore` (e.g. `main`). Run `git switch simulator` and never `git add .` there.

### Notes on the sim data

- **Mock-data tagging**: The drone and course names end in "(SIM)". The system configuration and every event carry `"mock_data": true`. Gate observations have `source = 'sim'`.
- **Coordinate frame**: The sim uses ENU (x East/forward, y North/left, z Up), so these rows have `frame = 'ENU'`. The seed data uses NED.
- **Battery**: The sim does not model battery, so `battery` is NULL for sim rows.
- **Attitude**: Roll, pitch and yaw in degrees, converted from the sim's quaternion (stored scalar-last).
- **Solver**: The drone flies with the simulator's default `solver/baseline.py`. Airgent's own autopilot will replace it later.
- **Security**: Row Level Security is on for all 13 tables with no policies, so Supabase's public web API can't read them. Our scripts connect as the database owner over an encrypted connection, so they aren't affected.

### Windows (PowerShell)

The same database commands on Windows, in PowerShell from the `airgent-group` folder. The `.sh` wrappers are for macOS/Linux, so Windows uses `psql` and the Python scripts directly. Install the PostgreSQL client from postgresql.org (or `winget install PostgreSQL.PostgreSQL.17`) and add its `bin` folder, for example `C:\Program Files\PostgreSQL\17\bin`, to `PATH`.

One-time setup:

```powershell
Copy-Item .env.example .env            # then put the password into DATABASE_URL
py -m venv .venv
.venv\Scripts\python.exe -m pip install "psycopg[binary]"
```

Load `.env` into the terminal (needed for psql only; the Python scripts read `.env` themselves):

```powershell
Get-Content .env | ForEach-Object { if ($_ -match '^\s*([^#=]+)=(.*)$') { Set-Item "env:$($matches[1].Trim())" $matches[2].Trim() } }
```

| macOS | Windows PowerShell |
|---|---|
| `grep -o '@[^/]*' .env` | `(Select-String -Path .env -Pattern '@[^/]*').Matches.Value` |
| `scripts/db.sh -f sql/counts.sql` | `psql $env:DATABASE_URL -f sql\counts.sql` |
| `scripts/db.sh -c '\dt'` | `psql $env:DATABASE_URL -c '\dt'` |
| `scripts/db.sh -f sql/queries.sql` | `psql $env:DATABASE_URL -f sql\queries.sql` |
| `.venv/bin/python scripts/db_roundtrip.py` | `.venv\Scripts\python.exe scripts\db_roundtrip.py` |

Notes:
- If `Activate.ps1` is blocked, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.
- If psql prints a "console code page" warning, it's harmless.
- The Elodin simulator pipeline needs macOS or Linux; on Windows use WSL.
