# Airgent: Setup Dev Environment demo (CECS 491A)

Part A follows the rubric for "Submission 1: Environment setup – individual", in the same order. Each item lists what to show, the exact commands and the screenshot to put in the proof PDF. Part B is the full simulator → database pipeline, if there is time or the professor asks for more.

Run every command in **Zed's built-in terminal** (View → Terminal, or Ctrl + backtick), from the project folder `~/Desktop/airgent-group`. That way the "using the code in the IDE" part is clearly in the IDE.

---

## Before class (5 min)

The team database is hosted on **Supabase** (managed PostgreSQL). Its connection string is in `.env`, which is gitignored. Load it into each new terminal once:

```bash
cd ~/Desktop/airgent-group
set -a; source .env; set +a            # exports DATABASE_URL for psql
psql "$DATABASE_URL" -c '\dt'               # expect: 13 tables
git fetch --all
```

- In the browser, signed in to Supabase, open the `airgent` project's **Table Editor**: https://supabase.com/dashboard/project/yciwissgtiwfeuebhmcc/editor

- Open Zed on `~/Desktop/airgent-group` (`zed .`), with `scripts/db_roundtrip.py` and `sql/schema.sql` in tabs.
- In the browser, signed in to GitHub as **lse2001**, open https://github.com/Colin-1-9/491-Airgent-Drone-Autonomy and the Pull requests tab.

---

## A1. GitHub repository for the team project, and my access (−1 if missing)

What to show:
1. The group repo in the browser, signed in as `lse2001`: https://github.com/Colin-1-9/491-Airgent-Drone-Autonomy
2. My own contribution: the `simulator` branch / PR #1 with the sim importer and SQL files.
3. Access from my machine: the clone, its remote, and a successful fetch.

```bash
git branch --show-current          # lucas
git remote -v
git fetch --all && git branch -a
git log --oneline -5 --all --author="$(git config user.name)"
```

Say: "This is our team repo, cloned on my machine. I work on my own branch, `lucas`, which is based on `simulator`. My sim importer and schema files were merged in PR #1."

Screenshot: browser on the repo page with my GitHub avatar visible (top right), plus the terminal output above.

---

## A2. Central database and its host (−1 if missing)

What to show: the database, where it is hosted, and that it has the team schema.

1. **The Supabase dashboard.** Open project `airgent` (ref `yciwissgtiwfeuebhmcc`, region us-east-2, PostgreSQL 17) on the **Table Editor**: https://supabase.com/dashboard/project/yciwissgtiwfeuebhmcc/editor
   - The left sidebar lists the 13 tables.
   - Click `flight_session`, then `telemetry_sample`, to show their rows.

2. **The hosted address.** Click **Connect** (top of the project page) → **Session pooler**. It shows:
   - Host: `aws-0-us-east-2.pooler.supabase.com`
   - Port: `5432`
   - User: `postgres.yciwissgtiwfeuebhmcc`
   - Database: `postgres`

   The same host is in my `.env`. This command prints only the host part, so the password stays hidden:

   ```bash
   grep -o '@[^/]*' .env
   ```

3. **Connect with psql** using `DATABASE_URL` from `.env`:

   ```bash
   set -a; source .env; set +a
   psql "$DATABASE_URL" -c "SELECT current_database(), current_user, inet_server_addr(), version();"
   psql "$DATABASE_URL" -c '\dt'          # 13 tables
   ```

Say: "Our central database is PostgreSQL hosted on Supabase, not on anyone's laptop. Every teammate connects to the same database with `DATABASE_URL` in their own `.env` file, which is gitignored, so the password never goes into the repo. The 13 tables come from our SDD v1.3 logical database design, Figures 10 and 11. They were created from `sql/schema.sql` and `sql/seed.sql` in the group repo."

Screenshot: the Supabase Table Editor, plus the terminal output of the commands above.

### How teammates get access

1. **Dashboard access.** Lucas invites them in Supabase: **Organization settings → Team → Invite member**, with the **Developer** role. They can then see the dashboard and copy the Session pooler URI from **Connect**.
2. **Database password.** Lucas shares it privately, by DM, never in the repo or the group chat. Teammates don't reset it; they just ask.
3. **Connect.** Each teammate runs:

   ```bash
   cp .env.example .env               # then put the password into DATABASE_URL
   .venv/bin/python scripts/db_roundtrip.py
   ```

   `match: YES` confirms they can save to and read from the shared database.
4. **Safety.** `.env` is gitignored, so the password is never committed.

Optional: show a row a teammate wrote (the `written_by` column in the round-trip output) as proof that everyone uses the same database.

---

## A3. IDE on my computer (−1 if not)

What to show in Zed:
1. The project tree for `airgent-group` (scripts/, sql/, sim/).
2. Extensions → Installed: **Postgres Language Server** and **SQL**.
3. `sql/schema.sql` open with SQL highlighting.
4. The built-in terminal panel open at the bottom, with `.venv` active:

```bash
source .venv/bin/activate
python --version
pip list | grep -i -E "psycopg|pymavlink|matplotlib"
```

Screenshot: Zed with the file tree, an open file and the terminal panel all in one window.

---

## A4. Save and retrieve data to and from the database using code in the IDE (−2 if cannot)

This is the item worth the most points. Run it in Zed's terminal, with `scripts/db_roundtrip.py` open in the editor above it.

```bash
.venv/bin/python scripts/db_roundtrip.py --note "demo for Prof in class"
```

What the output shows:
- **DSN**: the Supabase pooler host, with the password masked as `****`.
- **Connected to** database `postgres` on the Supabase server.
- **SAVE**: an `INSERT INTO flight_event ... RETURNING event_id`, with the new id.
- **RETRIEVE (new connection)**: a `SELECT` by that id returns the same row, `match: YES`.
- **All demo rows**: earlier runs are still stored, so the data persists.

Then prove it is really in the database, from outside Python:

```bash
psql "$DATABASE_URL" -c "SELECT occurred_at, type, command_or_error->>'note' AS note
                    FROM flight_event WHERE type = 'db_roundtrip_demo'
                    ORDER BY occurred_at DESC LIMIT 3;"
```

Then show it in the Supabase dashboard:
1. Switch to the Table Editor → `flight_event` and click **Refresh**.
2. Sort by `occurred_at` descending, or filter `type` = `db_roundtrip_demo`.
3. The new row is at the top, with the same note, "demo for Prof in class".

If the professor wants to type the note: `.venv/bin/python scripts/db_roundtrip.py --note "<their text>"`, then run the query again.

Bigger version (if there is time): run Part B, steps B4 and B5. They import a full simulated race (about 170 rows) with `scripts/import_sim_run.py` and read it back with `sql/queries.sql`.

Screenshot: Zed with `db_roundtrip.py` in the editor and its SAVE / RETRIEVE output in the terminal below, plus the `psql` query and the new row in the Supabase Table Editor.

---

## Screenshots needed in the proof PDF

| Rubric item | Already in PDF? | Add |
|---|---|---|
| A1 GitHub repo + my access | Page 3 shows an older local repo, not the group repo | Group repo page in the browser as lse2001, and the `git remote -v` / `git fetch` output |
| A2 Central DB + host | Page 4 shows the old local DB | Supabase Table Editor, Connect → Session pooler host, and the psql host/version query |
| A3 IDE | Pages 1–2 (Zed extensions, .venv) | Optional: Zed window with the terminal panel open |
| A4 Save + retrieve via code in IDE | Not covered | `db_roundtrip.py` SAVE / RETRIEVE output in Zed's terminal, plus the psql check and the new row in the Supabase Table Editor |

---

# Part B: simulator → database pipeline

The rest of this file runs a simulated drone race with the AI Grand Prix practice simulator (Elodin physics plus Betaflight SITL), then loads the flight into the team's Supabase database.

With one terminal: stop the sim with Ctrl-C after the `[RACE]` line, run step B3, then `cd ~/Desktop/airgent-group` and continue with B4 and B5.

---

## B0. One-time check (before class)

```bash
cd ~/Desktop/airgent-group
source ~/.cargo/env          # puts elodin and elodin-db on PATH
elodin --version             # expect: elodin 0.17.3
set -a; source .env; set +a  # DATABASE_URL for psql
psql "$DATABASE_URL" -c '\dt'     # expect: 13 tables
```

---

## B1. Show the database schema and the current data

```bash
cd ~/Desktop/airgent-group
psql "$DATABASE_URL" -c '\dt'
psql "$DATABASE_URL" -f sql/queries.sql
```

What to point out:
- The 13 tables come from SDD v1.3, Figures 10 and 11.
- The two seed sessions are "SITL Copter" sessions.
- The earlier sim session is "AI-GP Sim Quad (SIM)".

---

## B2. Run a race in the simulator

**Terminal 1**:

```bash
cd ~/Desktop/airgent-group/sim/ai-grand-prix
source .venv/bin/activate
source ~/.cargo/env
elodin editor sim/main.py
```

The Elodin editor opens a 3D view of the drone flying through the 3 gates.

When the race finishes (about 15 s of sim time), the terminal prints a line like this:

```text
[RACE] course=easy gates_passed=3/3 lap_time=9.64s status=COMPLETE pass_times=[6.79,8.27,9.64]
```

Close the editor window, or press **Ctrl-C** in the terminal.

> If the editor won't open, run the race headless with `elodin run sim/main.py` instead. Press Ctrl-C after the `[RACE]` line, because the process does not exit on its own.

Each run creates a new numbered folder of recorded data. Run this to see them:

```bash
ls -d betaflight_db*
```

The newest folder is your run. The commands below assume it is `betaflight_db001`. If yours has a different number, change it in the commands.

---

## B3. Export the run to CSV

Still in `sim/ai-grand-prix`:

```bash
elodin-db export betaflight_db001 --format csv --flatten --join -o dbs/betaflight_db001-csv
ls -lh dbs/betaflight_db001-csv
head -c 600 dbs/betaflight_db001-csv/drone.csv
```

What to point out:
- `drone.csv` has one row per 1 ms tick. Its columns include:
  - position and quaternion (`world_pos_*`)
  - velocity (`world_vel_*`)
  - IMU (`accel_*`, `gyro_*`, `mag_*`, `baro_0`)
  - motor commands
  - `sim_time_0`
  - `gate_pass_times_*`
- `gate_0/1/2.csv` hold the gate positions.

---

## B4. Import the run into the Supabase database

**Terminal 2**:

```bash
cd ~/Desktop/airgent-group
.venv/bin/python scripts/import_sim_run.py sim/ai-grand-prix/dbs/betaflight_db001-csv
```

Expected output: a new `session_id`, the race result, and the row counts. For example:

```text
race: gates_passed=3/3 lap_time=9.641 ...
"flight_session": 1, "telemetry_sample": 151, "flight_event": 7, "observation": 3
```

How the import works:
- It only inserts rows, never updates or deletes.
- It reuses the existing sim drone, configuration and course.
- Each run adds a new flight session with:
  - telemetry at 10 Hz
  - events: takeoff, each gate pass, race complete
  - gate observations
- The rows go to the shared Supabase database (`DATABASE_URL` in `.env`). Refresh `flight_session` in the Supabase Table Editor and the new session appears there.

---

## B5. Show the new data

```bash
psql "$DATABASE_URL" -f sql/queries.sql
```

What to point out:
- **Flight sessions**: the new "AI-GP Sim Quad (SIM)" session, Autonomous Course, Completed.
- **Telemetry summary**: about 151 samples, max altitude about 1.8 m.
- **Flight events**: takeoff, then `gate_pass` for Gates 1, 2 and 3, then `race_complete` with the lap time.
- **Course gates vs. observed**: where each gate is set in the course next to where the drone actually crossed it.

Optional extra queries:

```bash
psql "$DATABASE_URL" -c "SELECT s.session_id, s.status, s.started_at, count(t.*) AS samples
                    FROM flight_session s JOIN drone d USING (drone_id)
                    LEFT JOIN telemetry_sample t USING (session_id)
                    WHERE d.name LIKE '%(SIM)%' GROUP BY 1,2,3 ORDER BY 3;"
```

```bash
psql "$DATABASE_URL" -c "SELECT observed_at, position, attitude, velocity
                    FROM telemetry_sample WHERE frame = 'ENU'
                    ORDER BY observed_at DESC LIMIT 10;"
```

```bash
psql "$DATABASE_URL" -c "SELECT command_or_error->>'lap_time_s' AS lap_time_s,
                           command_or_error->'pass_times_s' AS pass_times
                    FROM flight_event WHERE type = 'race_complete';"
```

---

## Viewing the database

The team database is the `airgent` project on Supabase (PostgreSQL 17). Inside Supabase the database itself is called `postgres`; the tables are in its `public` schema. The quickest way to browse it is the Supabase dashboard: **Table Editor** to browse rows, **SQL Editor** to run queries.

**In Terminal**

Open a shell:

```bash
set -a; source .env; set +a
psql "$DATABASE_URL"
```

Useful commands inside the shell:

| Command | What it does |
|---|---|
| `\dt` | List tables |
| `\d telemetry_sample` | Show a table's columns |
| `SELECT * FROM flight_session;` | List sessions |
| `SELECT * FROM flight_event ORDER BY occurred_at;` | List events |
| `\x` | Switch wide rows to a vertical layout |
| `\q` | Quit |

This one-liner lists every session with its drone name:

```bash
psql "$DATABASE_URL" -c "SELECT d.name, s.started_at, s.status FROM flight_session s JOIN drone d USING (drone_id) ORDER BY s.started_at;"
```

**In a GUI**

Install any one of these:

```bash
brew install --cask tableplus
```

```bash
brew install --cask postico
```

```bash
brew install --cask pgadmin4
```

```bash
brew install --cask dbeaver-community
```

Paste the `DATABASE_URL` from `.env` as the connection URL, or enter the parts from Supabase → **Connect** → **Session pooler**:
- Host: `aws-0-us-east-2.pooler.supabase.com`
- Port: `5432`
- User: `postgres.yciwissgtiwfeuebhmcc`
- Password: the team's database password
- Database: **`postgres`**
- SSL: required

The sim rows have "(SIM)" in the drone or course name.

## Troubleshooting: "the database is empty after a run"

- **Wrong database.** Check that `DATABASE_URL` is set in this terminal (`echo ${DATABASE_URL%%:*}` prints `postgresql`). If it is empty, run `set -a; source .env; set +a`.- **"connection refused" or "network unreachable".** Use the **Session pooler** URI from Supabase, not the direct connection, which is IPv6-only on the free plan.
- **The run was not imported.** The simulator does not write to Postgres by itself. A race shows up only after step B3 (export) and step B4 (`import_sim_run.py`).
- **The GUI was not refreshed.** If the app was open before the import, refresh or reconnect.
- **The `elodin` commands are not found.** Run `source ~/.cargo/env` in that terminal.

---

## Notes for questions

- **Mock-data tagging**: The drone and course names end in "(SIM)". The system configuration and every event carry `"mock_data": true`. Gate observations have `source = 'sim'`.
- **Coordinate frame**: The sim uses ENU (x East/forward, y North/left, z Up), so these rows have `frame = 'ENU'`. The seed data uses NED.
- **Battery**: The sim does not model battery, so `battery` is NULL for sim rows.
- **Attitude**: Roll, pitch and yaw in degrees, converted from the sim's quaternion (stored scalar-last).
- **Solver**: The drone flies with the simulator's default `solver/baseline.py`. Airgent's own autopilot will replace it later.
