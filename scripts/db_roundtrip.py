"""Save a row to the airgent database from Python, then read it back.

This is the "save and retrieve data using code in the IDE" demo. Run it from
Zed's built-in terminal (View > Terminal, or ctrl-`):

    .venv/bin/python scripts/db_roundtrip.py
    .venv/bin/python scripts/db_roundtrip.py --note "demo for Prof"
    .venv/bin/python scripts/db_roundtrip.py --dsn "postgresql:///airgent"   # force the local DB

It picks the most recent flight session and adds one flight_event of type
'db_roundtrip_demo' to it (tagged mock_data). Then it opens a NEW connection,
reads that row back by its id, and prints it. Finally it lists the last few
demo rows so you can see earlier runs are still there.

The DSN defaults to DATABASE_URL (from the environment or the repo's .env file),
which points at the team's shared Supabase database. Without it, the script
falls back to "dbname=airgent", the local database. See scripts/airgent_db.py.
The script only inserts. It never updates or deletes.
"""

import argparse
import getpass
import json
import socket
from datetime import datetime, timezone

import psycopg
from psycopg.types.json import Jsonb

from airgent_db import default_dsn, redact

EVENT_TYPE = "db_roundtrip_demo"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dsn", default=default_dsn())
    ap.add_argument("--note", default="hello from the IDE")
    args = ap.parse_args()

    payload = {
        "mock_data": True,
        "note": args.note,
        "written_by": getpass.getuser(),
        "host": socket.gethostname(),
        "client_time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }

    print(f"DSN: {redact(args.dsn)}")

    # ---- SAVE -------------------------------------------------------------
    with psycopg.connect(args.dsn) as conn, conn.cursor() as cur:
        cur.execute("SELECT current_database(), current_user, "
                    "inet_server_addr()::text, current_setting('port'), version()")
        db, user, addr, port, version = cur.fetchone()
        where = f"{addr}:{port}" if addr else f"localhost (Unix socket), port {port}"
        print(f"Connected to database '{db}' as '{user}' on {where}")
        print(f"  {version.split(',')[0]}\n")

        cur.execute("""SELECT s.session_id, d.name, s.started_at
                       FROM flight_session s JOIN drone d USING (drone_id)
                       ORDER BY s.started_at DESC LIMIT 1""")
        row = cur.fetchone()
        if row is None:
            raise SystemExit("No flight_session rows yet. Load sql/seed.sql or import a sim run first.")
        session_id, drone, started = row

        cur.execute("""INSERT INTO flight_event (session_id, occurred_at, type, status, command_or_error)
                       VALUES (%s, now(), %s, 'ok', %s)
                       RETURNING event_id""",
                    (session_id, EVENT_TYPE, Jsonb(payload)))
        event_id = cur.fetchone()[0]
        conn.commit()
        print("SAVE")
        print(f"  INSERT INTO flight_event ... RETURNING event_id  ->  {event_id}")
        print(f"  session: {session_id} ({drone}, started {started:%Y-%m-%d %H:%M})")
        print(f"  payload: {json.dumps(payload)}\n")

    # ---- RETRIEVE (fresh connection, so it really comes from the DB) -------
    with psycopg.connect(args.dsn) as conn, conn.cursor() as cur:
        cur.execute("""SELECT event_id, occurred_at, type, status, command_or_error
                       FROM flight_event WHERE event_id = %s""", (event_id,))
        eid, at, typ, status, data = cur.fetchone()
        print("RETRIEVE (new connection)")
        print(f"  SELECT ... FROM flight_event WHERE event_id = '{eid}'")
        print(f"  occurred_at={at:%Y-%m-%d %H:%M:%S %Z}  type={typ}  status={status}")
        print(f"  note={data['note']!r}  written_by={data['written_by']}")
        print(f"  match: {'YES' if data == payload else 'NO'}\n")

        cur.execute("SELECT count(*) FROM flight_event WHERE type = %s", (EVENT_TYPE,))
        total = cur.fetchone()[0]
        cur.execute("""SELECT occurred_at, command_or_error->>'note', command_or_error->>'written_by'
                       FROM flight_event WHERE type = %s ORDER BY occurred_at DESC LIMIT 5""", (EVENT_TYPE,))
        print(f"All demo rows in the database: {total} (latest 5)")
        for at, note, who in cur.fetchall():
            print(f"  {at:%Y-%m-%d %H:%M:%S}  {who:<10} {note}")


if __name__ == "__main__":
    main()
