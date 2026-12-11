# Airgent: Setup Dev Environment demo (CECS 491A)

Run everything in Zed's terminal, in `~/Desktop/airgent-group`.

## Before class

```bash
pkill -f 'elodin render-server'; pkill -f 'sim/main.py'; pkill -f betaflight_SITL
git switch simulator
scripts/db.sh -f sql/counts.sql        # Supabase answers with row counts
```

- Zed open on the project, with `scripts/db_roundtrip.py` and `sql/schema.sql` in tabs and the terminal open (font up: Cmd + =).
- Browser tab 1: GitHub as **lse2001** → https://github.com/Colin-1-9/491-Airgent-Drone-Autonomy
- Browser tab 2: Supabase Table Editor → https://supabase.com/dashboard/project/yciwissgtiwfeuebhmcc/editor

---

## A1. Team GitHub repo and my access

Show the repo page in tab 1 (my avatar top right, PR #1), then:

```bash
git branch --show-current; git remote -v
git log --oneline -5 --author="$(git config user.name)"
```

**Say:** "This is our team repo, cloned on my machine. I work on the `simulator` branch; my importer and schema were merged in PR #1."

**Expect:** `simulator`, the Colin-1-9 remote, my recent commits.

---

## A2. Central database and its host

In tab 2, show the 13 tables and click `flight_session`. Then **Connect → Session pooler** to show the host.

```bash
grep -o '@[^/]*' .env
scripts/db.sh -f sql/counts.sql
scripts/db.sh -c '\dt'
scripts/db.sh -f sql/queries.sql
```

**Say:** "Our central database is PostgreSQL 17 hosted on Supabase, not on a laptop. The whole team connects to it with a gitignored `.env` file. The 13 tables are from our SDD logical design."

**Expect:** host `aws-0-us-east-2.pooler.supabase.com`, PostgreSQL 17, row counts per table, 13 tables, then the flight sessions, telemetry, events and gates.

---

## A3. IDE

In Zed, show the file tree, Extensions → **Postgres Language Server** and **SQL**, and `sql/schema.sql` highlighted.

```bash
.venv/bin/pip list | grep -i -E "psycopg|pymavlink|matplotlib"
```

**Say:** "I use Zed with the Postgres and SQL extensions, and a project virtual environment with the psycopg driver."

**Expect:** psycopg 3.3, pymavlink, matplotlib.

---

## A4. Save and retrieve data from code

With `scripts/db_roundtrip.py` open in the editor:

```bash
.venv/bin/python scripts/db_roundtrip.py --note "demo for Prof in class"
```

Then refresh `flight_event` in tab 2 and sort by `occurred_at`, newest first.

**Say:** "This saves a flight event to Supabase, then reads it back by its id on a new connection. `match: YES` means it really came from the database."

**Expect:** the Supabase DSN with `****` for the password, SAVE with a new id, RETRIEVE with `match: YES`, and the new row in the Table Editor.

---

## B (optional). Simulator → database in one command

```bash
scripts/sim_pipeline.sh               # 3D editor; close it after the [RACE] line
scripts/sim_pipeline.sh --headless    # no window
```

**Say:** "This flies a race in our simulator (Elodin physics and Betaflight firmware), exports the telemetry, and my importer loads it into the shared database."

**Expect:** counts before, the `[RACE] ... gates_passed=3/3 lap_time=...` line, export, import (about 151 telemetry rows and 7 events), then counts after and the new session's events. Refresh `flight_session` in tab 2 to show it.
