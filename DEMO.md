# Airgent demo: AI Grand Prix sim → airgent database

This demo runs a simulated drone race with the AI Grand Prix practice simulator, then loads the flight into the `airgent` PostgreSQL database. The simulator is Elodin physics plus Betaflight SITL.

Every command starts from the project folder, `~/Desktop/airgentv1`.

The demo is written for two terminals, but one terminal works too. With two, the sim stays open in Terminal 1 and the database work happens in Terminal 2. With one, stop the sim with Ctrl-C after the `[RACE]` line, run step 3, then `cd ~/Desktop/airgentv1` and continue with steps 4 and 5.

---

## 0. One-time check (before class)

```bash
cd ~/Desktop/airgentv1
source ~/.cargo/env          # puts elodin and elodin-db on PATH
elodin --version             # expect: elodin 0.17.3
psql -d airgent -c '\dt'     # expect: 13 tables
```

---

## 1. Show the database schema and the current data

```bash
cd ~/Desktop/airgentv1
psql -d airgent -c '\dt'
psql -d airgent -f sql/queries.sql
```

What to point out:
- The 13 tables come from SDD v1.3, Figures 10 and 11.
- The two seed sessions are "SITL Copter" sessions.
- The earlier sim session is "AI-GP Sim Quad (SIM)".

---

## 2. Run a race in the simulator

**Terminal 1**:

```bash
cd ~/Desktop/airgentv1/sim/ai-grand-prix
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

## 3. Export the run to CSV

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

## 4. Import the run into the airgent database

**Terminal 2**:

```bash
cd ~/Desktop/airgentv1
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

---

## 5. Show the new data

```bash
psql -d airgent -f sql/queries.sql
```

What to point out:
- **Flight sessions**: the new "AI-GP Sim Quad (SIM)" session, Autonomous Course, Completed.
- **Telemetry summary**: about 151 samples, max altitude about 1.8 m.
- **Flight events**: takeoff, then `gate_pass` for Gates 1, 2 and 3, then `race_complete` with the lap time.
- **Course gates vs. observed**: where each gate is set in the course next to where the drone actually crossed it.

Optional extra queries:

```bash
psql -d airgent -c "SELECT s.session_id, s.status, s.started_at, count(t.*) AS samples
                    FROM flight_session s JOIN drone d USING (drone_id)
                    LEFT JOIN telemetry_sample t USING (session_id)
                    WHERE d.name LIKE '%(SIM)%' GROUP BY 1,2,3 ORDER BY 3;"
```

```bash
psql -d airgent -c "SELECT observed_at, position, attitude, velocity
                    FROM telemetry_sample WHERE frame = 'ENU'
                    ORDER BY observed_at DESC LIMIT 10;"
```

```bash
psql -d airgent -c "SELECT command_or_error->>'lap_time_s' AS lap_time_s,
                           command_or_error->'pass_times_s' AS pass_times
                    FROM flight_event WHERE type = 'race_complete';"
```

---

## Viewing the database

The database is named `airgent`. It runs locally under Homebrew PostgreSQL 17.

**In Terminal**

Open a shell:

```bash
psql -d airgent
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
psql -d airgent -c "SELECT d.name, s.started_at, s.status FROM flight_session s JOIN drone d USING (drone_id) ORDER BY s.started_at;"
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

Connect with these settings:
- Host: `127.0.0.1`
- Port: `5432`
- User: `lucas`
- Password: leave blank
- Database: **`airgent`**

The sim rows have "(SIM)" in the drone or course name.

## Troubleshooting: "the database is empty after a run"

- **Wrong database.** The server also has a default database called `postgres`, and it is empty. Plain `psql`, or a GUI with no database set, may open that one. Always use `-d airgent`, or set Database = `airgent` in the GUI.
- **The run was not imported.** The simulator does not write to Postgres by itself. A race shows up only after step 3 (export) and step 4 (`import_sim_run.py`).
- **The GUI was not refreshed.** If the app was open before the import, refresh or reconnect.
- **The `elodin` commands are not found.** Run `source ~/.cargo/env` in that terminal.

---

## Notes for questions

- **Mock-data tagging**: The drone and course names end in "(SIM)". The system configuration and every event carry `"mock_data": true`. Gate observations have `source = 'sim'`.
- **Coordinate frame**: The sim uses ENU (x East/forward, y North/left, z Up), so these rows have `frame = 'ENU'`. The seed data uses NED.
- **Battery**: The sim does not model battery, so `battery` is NULL for sim rows.
- **Attitude**: Roll, pitch and yaw in degrees, converted from the sim's quaternion (stored scalar-last).
- **Solver**: The drone flies with the simulator's default `solver/baseline.py`. Airgent's own autopilot will replace it later.
