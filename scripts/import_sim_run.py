"""Import one AI Grand Prix (Elodin + Betaflight SITL) sim run into the airgent database.

The run is first exported to CSV with:
    elodin-db export betaflight_db000 --format csv --flatten --join -o dbs/betaflight_db000-csv

Usage:
    .venv/bin/python scripts/import_sim_run.py sim/ai-grand-prix/dbs/betaflight_db000-csv [--hz 10] [--dsn DSN]

The DSN defaults to DATABASE_URL from the environment or .env (the shared Supabase
database), falling back to "dbname=airgent" locally. See scripts/airgent_db.py.

Every row written is mock data from the simulator. It is tagged so it can be told
apart from real flights:
  - drone.name 'AI-GP Sim Quad (SIM)', controller_type 'Betaflight SITL (Elodin sim)'
  - system_configuration.settings has {"mock_data": true, "source": "elodin ai-grand-prix"}
  - course.name ends in '(SIM)'
  - every flight_event.command_or_error has {"mock_data": true, "source_run": ...}
  - observation.source = 'sim'
The script only inserts. It never drops, truncates, updates or deletes.
"""

import argparse
import csv
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from airgent_db import default_dsn, redact

DRONE_NAME = "AI-GP Sim Quad (SIM)"
CONTROLLER = "Betaflight SITL (Elodin sim)"
COURSE_NAME = "AI-GP easy course (SIM)"
COURSE_FRAME = "ENU from sim origin (Elodin world, +X East)"
SOURCE = "elodin ai-grand-prix"


def fnum(value):
    return float(value) if value not in ("", None) else None


def quat_to_euler_deg(qx, qy, qz, qw):
    """Elodin stores quaternions scalar-last. Returns roll, pitch, yaw in degrees."""
    roll = math.atan2(2 * (qw * qx + qy * qz), 1 - 2 * (qx * qx + qy * qy))
    pitch = math.asin(max(-1.0, min(1.0, 2 * (qw * qy - qz * qx))))
    yaw = math.atan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))
    return [round(math.degrees(a), 4) for a in (roll, pitch, yaw)]


def read_drone(path):
    """Read drone.csv, forward-filling blank cells left by the joined export."""
    rows, last = [], {}
    with open(path, newline="") as f:
        for raw in csv.DictReader(f):
            row = {k: (v if v != "" else last.get(k, "")) for k, v in raw.items()}
            last = row
            rows.append(row)
    return rows


def gate_positions(export_dir):
    gates = []
    for path in sorted(export_dir.glob("gate_*.csv")):
        with open(path, newline="") as f:
            first = next(csv.DictReader(f))
        idx = int(path.stem.split("_")[1])
        gates.append((idx, [float(first[f"world_pos_{a}"]) for a in "xyz"]))
    return gates


def gate_pass_times(rows, n_gates):
    times = []
    for i in range(n_gates):
        col = f"gate_pass_times_{i}"
        vals = [float(r[col]) for r in rows if r.get(col) not in ("", None)]
        valid = [v for v in vals if v >= 0]
        times.append(min(valid) if valid else None)
    return times


def get_or_create(cur, select_sql, select_args, insert_sql, insert_args):
    cur.execute(select_sql, select_args)
    hit = cur.fetchone()
    if hit:
        return hit[0], False
    cur.execute(insert_sql, insert_args)
    return cur.fetchone()[0], True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("export_dir", type=Path)
    ap.add_argument("--hz", type=float, default=10.0, help="telemetry sample rate to keep (sim runs at 1000 Hz)")
    ap.add_argument("--dsn", default=default_dsn())
    ap.add_argument("--started-at", help="ISO time for the session start (default: export folder mtime minus run length)")
    args = ap.parse_args()

    export_dir = args.export_dir.resolve()
    rows = read_drone(export_dir / "drone.csv")
    rows = [r for r in rows if r.get("sim_time_0")]
    gates = gate_positions(export_dir)
    passes = gate_pass_times(rows, len(gates))
    duration = float(rows[-1]["sim_time_0"])
    run_name = export_dir.name

    if args.started_at:
        started_at = datetime.fromisoformat(args.started_at)
    else:
        mtime = datetime.fromtimestamp((export_dir.parent.parent / run_name.replace("-csv", "")).stat().st_mtime
                                       if (export_dir.parent.parent / run_name.replace("-csv", "")).exists()
                                       else export_dir.stat().st_mtime, tz=timezone.utc)
        started_at = mtime - timedelta(seconds=duration)
    started_at = started_at.astimezone(timezone.utc)
    at = lambda t: started_at + timedelta(seconds=t)  # noqa: E731

    gates_passed = sum(t is not None for t in passes)
    completed = gates_passed == len(gates)
    lap_time = passes[-1] if completed else None
    tag = {"mock_data": True, "source": SOURCE, "source_run": run_name}

    # Down-sample to --hz
    step = 1.0 / args.hz
    samples, next_t = [], 0.0
    for r in rows:
        t = float(r["sim_time_0"])
        if t + 1e-9 >= next_t:
            samples.append(r)
            next_t += step

    home = [float(rows[0][f"world_pos_{a}"]) for a in "xyz"]
    counts = {}

    print(f"Importing into {redact(args.dsn)}")
    with psycopg.connect(args.dsn) as conn, conn.cursor() as cur:
        drone_id, new = get_or_create(
            cur, "SELECT drone_id FROM drone WHERE name = %s", (DRONE_NAME,),
            "INSERT INTO drone (name, controller_type) VALUES (%s, %s) RETURNING drone_id", (DRONE_NAME, CONTROLLER))
        counts["drone"] = int(new)

        cur.execute("SELECT config_id FROM system_configuration WHERE settings->>'source' = %s ORDER BY version LIMIT 1", (SOURCE,))
        hit = cur.fetchone()
        if hit:
            config_id, counts["system_configuration"] = hit[0], 0
        else:
            cur.execute("SELECT coalesce(max(version), 0) + 1 FROM system_configuration")
            version = cur.fetchone()[0]
            cur.execute(
                "INSERT INTO system_configuration (version, limits, settings) VALUES (%s, %s, %s) RETURNING config_id",
                (version, Jsonb({}), Jsonb({**{k: v for k, v in tag.items() if k != "source_run"},
                                            "simulator": "Elodin 0.17.3 + Betaflight SITL",
                                            "solver": "solver.baseline", "physics_dt_s": 0.001,
                                            "frame": "ENU"})))
            config_id, counts["system_configuration"] = cur.fetchone()[0], 1

        course_id, new = get_or_create(
            cur, "SELECT course_id FROM course WHERE name = %s", (COURSE_NAME,),
            "INSERT INTO course (name, coordinate_frame) VALUES (%s, %s) RETURNING course_id", (COURSE_NAME, COURSE_FRAME))
        counts["course"] = int(new)
        counts["course_gate"] = 0
        if new:
            for idx, pos in gates:
                cur.execute("INSERT INTO course_gate (course_id, gate_order, gate_key, expected_pose) VALUES (%s, %s, %s, %s)",
                            (course_id, idx + 1, f"Gate {idx + 1}", pos))
                counts["course_gate"] += 1

        cur.execute(
            """INSERT INTO flight_session (drone_id, config_id, course_id, mode, status, started_at, ended_at, home_position)
               VALUES (%s, %s, %s, 'Autonomous Course', %s, %s, %s, %s) RETURNING session_id""",
            (drone_id, config_id, course_id, "Completed" if completed else "Aborted", started_at, at(duration), home))
        session_id = cur.fetchone()[0]
        counts["flight_session"] = 1

        tel = []
        for r in samples:
            pos = [round(float(r[f"world_pos_{a}"]), 4) for a in "xyz"]
            vel = [round(float(r[f"world_vel_{a}"]), 4) for a in "xyz"]
            att = quat_to_euler_deg(*(float(r[f"world_pos_q{i}"]) for i in range(4)))
            tel.append((session_id, at(float(r["sim_time_0"])), pos, att, vel, pos[2], None,
                        "valid", "ENU", "m, m/s, deg (battery not simulated)"))
        cur.executemany(
            """INSERT INTO telemetry_sample (session_id, observed_at, position, attitude, velocity, altitude, battery,
                                             validity, frame, units) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", tel)
        counts["telemetry_sample"] = len(tel)

        def pos_at(t):
            return min(rows, key=lambda r: abs(float(r["sim_time_0"]) - t))

        events = []
        takeoff = next((r for r in rows if float(r["world_pos_z"]) > home[2] + 0.5), None)
        events.append((0.0, "sim_start", "ok", {**tag, "solver": "solver.baseline"}))
        if takeoff:
            events.append((float(takeoff["sim_time_0"]), "takeoff", "ok", {**tag, "altitude_m": round(float(takeoff["world_pos_z"]), 3)}))
        obs = []
        for (idx, gpos), t in zip(gates, passes):
            if t is None:
                events.append((duration, "gate_missed", "failed", {**tag, "gate": f"Gate {idx + 1}"}))
                continue
            r = pos_at(t)
            dpos = [round(float(r[f"world_pos_{a}"]), 4) for a in "xyz"]
            events.append((t, "gate_pass", "ok", {**tag, "gate": f"Gate {idx + 1}", "pass_time_s": round(t, 3), "drone_pos": dpos}))
            obs.append((session_id, at(t), dpos))
        events.append((lap_time if completed else duration, "race_complete" if completed else "race_dnf",
                       "ok" if completed else "failed",
                       {**tag, "gates_passed": gates_passed, "gates_total": len(gates),
                        "lap_time_s": round(lap_time, 3) if lap_time else None,
                        "pass_times_s": [round(t, 3) if t else None for t in passes]}))
        events.append((duration, "sim_end", "ok", {**tag, "sim_duration_s": round(duration, 3)}))
        cur.executemany(
            "INSERT INTO flight_event (session_id, occurred_at, type, status, command_or_error) VALUES (%s,%s,%s,%s,%s)",
            [(session_id, at(t), typ, st, Jsonb(d)) for t, typ, st, d in events])
        counts["flight_event"] = len(events)

        cur.executemany(
            """INSERT INTO observation (session_id, kind, observed_at, pose, confidence, source, validity)
               VALUES (%s, 'gate', %s, %s, 1.0, 'sim', 'valid')""", obs)
        counts["observation"] = len(obs)

    print(f"session_id={session_id}")
    print(f"race: gates_passed={gates_passed}/{len(gates)} lap_time={lap_time} pass_times={passes}")
    print(json.dumps(counts, indent=2))


if __name__ == "__main__":
    main()
