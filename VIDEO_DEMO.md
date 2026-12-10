# Video demo: simulator → Airgent database (Lucas Seitz)

A 3–5 minute recording for the individual Student Work Report. It covers the three use cases I worked on:
- **Simulation Environment Integration**: running the AI Grand Prix simulator
- **Drone to Computer Communication**: getting the drone's telemetry out of the sim
- **Flight Data Pipeline**: loading that data into the `airgent` database and reading it back

Run everything in **Zed's built-in terminal** (View → Terminal) so the video shows the IDE.

---

## Before recording (not on camera)

Open Zed on the project:

```bash
cd ~/Desktop/airgent-group
zed .
```

In Zed's terminal:

```bash
set -a; source .env; set +a            # DATABASE_URL = the team's Supabase database
psql "$DATABASE_URL" -c '\dt'                # expect 13 tables
source ~/.cargo/env                     # puts elodin and elodin-db on PATH
source .venv/bin/activate
ls -d sim/ai-grand-prix/betaflight_db*  # the next run gets the next number
```

The last run on disk is `betaflight_db002`, so this recording's run will be **`betaflight_db003`**. If `ls` shows a higher number, add 1 to it and use that number everywhere below.

Open these files in Zed tabs: `scripts/import_sim_run.py`, `scripts/db_roundtrip.py`, `sql/schema.sql`.

Close other apps and notifications. Make the terminal font bigger (Cmd + =) so it's readable on video.

---

## 1. Intro: the code (about 20 s)

No commands. Show `scripts/import_sim_run.py` in Zed and scroll slowly through it.

**What to say:** "I'm Lucas Seitz from the Airgent team. My part was integrating the drone simulator and building the pipeline that gets flight data into our database. This is the importer I wrote. It reads a simulated flight, converts it to our database's format, and inserts it. Everything goes in our team's shared PostgreSQL database, hosted on Supabase, whose schema I built from our design document."

---

## 2. Show the database before the run (about 20 s)

```bash
psql "$DATABASE_URL" -c '\dt'
psql "$DATABASE_URL" -c "SELECT d.name AS drone, s.mode, s.status, s.started_at
                    FROM flight_session s JOIN drone d USING (drone_id)
                    ORDER BY s.started_at;"
```

**What to say:** "Here are the 13 tables from our SDD logical database design: flights, telemetry, events, courses, missions. These are the flight sessions stored right now. After the next race there will be one more."

---

## 3. Run a race in the simulator (about 45 s)

```bash
cd sim/ai-grand-prix
source .venv/bin/activate
elodin editor sim/main.py
```

The Elodin editor opens a 3D view and the drone flies through 3 gates. Wait for the line in the terminal:

```text
[RACE] course=easy gates_passed=3/3 lap_time=9.xx s status=COMPLETE ...
```

Then close the editor window (or press Ctrl-C).

> If the editor won't open, use `elodin run sim/main.py` instead and press Ctrl-C after the `[RACE]` line.

**What to say:** "This is the AI Grand Prix practice simulator. Elodin handles the physics, and the flight controller is Betaflight running in software (SITL), the same firmware a real drone runs. The drone flies the course autonomously, and the sim records every sensor reading and motor command at 1,000 times a second. This is our test environment, so we can try autonomy code safely before it goes near real hardware. The race finished: 3 of 3 gates, with the lap time printed here."

---

## 4. Export the flight data (about 30 s)

Still in `sim/ai-grand-prix`:

```bash
elodin-db export betaflight_db003 --format csv --flatten --join -o dbs/betaflight_db003-csv
ls -lh dbs/betaflight_db003-csv
head -c 400 dbs/betaflight_db003-csv/drone.csv
```

**What to say:** "The run is saved in the sim's own database. I export it to CSV. `drone.csv` has one row per millisecond: position, attitude, velocity, IMU readings, motor commands and gate pass times. This is the telemetry the drone sends back to the computer. On the real drone it would come over MAVLink; here it comes from the simulator."

---

## 5. Import the run into the Airgent database (about 30 s)

```bash
cd ~/Desktop/airgent-group
.venv/bin/python scripts/import_sim_run.py sim/ai-grand-prix/dbs/betaflight_db003-csv
```

Expected output: the race result and the rows added, about 1 flight session, 151 telemetry samples, 7 flight events and 3 observations.

**What to say:** "Now my importer loads the run. It downsamples telemetry to 10 Hz, converts the attitude to roll, pitch and yaw, and creates one flight session with takeoff, gate-pass and race-complete events, plus where the drone actually crossed each gate. It only inserts, never updates or deletes, and every row is tagged as simulated data so we can tell it apart from real flights."

---

## 6. Show the new data (about 40 s)

```bash
psql "$DATABASE_URL" -f sql/queries.sql
```

Scroll to point at each section as you talk.

**What to say:** "Here's the result. The new session is at the bottom of Flight sessions: the sim drone, Autonomous Course, Completed. The telemetry summary shows about 151 samples and a max altitude near 1.9 meters. The events list takeoff, each gate pass, then race complete with the lap time. The last table compares where each gate is on the course with where the drone actually passed it. That comparison is what we'll use to measure how well our own autonomy code flies."

---

## 7. Save and retrieve from code (about 30 s)

Show `scripts/db_roundtrip.py` in the editor for a moment, then:

```bash
.venv/bin/python scripts/db_roundtrip.py --note "video demo"
```

**What to say:** "Finally, a quick round trip from Python. This script saves a flight event to the database, then opens a new connection and reads it back by its id. It prints `match: YES`, so the data really was stored and retrieved. Our app code will save and load flights this same way."

---

## 8. Wrap up (about 10 s)

**What to say:** "So that's my work: the simulator set up as our test environment, the drone's telemetry exported from it, and a pipeline that stores each flight in our shared database schema so the team can query and compare runs. The code is on the `simulator` branch of our team repo."

---

## After recording

- Upload to YouTube as **Unlisted** and put the link in your individual PDF (file name starting with "Lucas Seitz").
- Running this adds one more flight session to the shared Supabase database. That's fine, because every sim row is tagged as mock data.
