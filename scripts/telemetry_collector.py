"""Collect drone telemetry and organize it into one standard record.

    flight controller --> source --> TelemetrySample --> screen + .jsonl file

Try it with no drone or simulator (made-up data):
    .venv\\Scripts\\python.exe scripts\\telemetry_collector.py --source fake --seconds 5

Read a real MAVLink flight controller (ArduPilot SITL, for example):
    .venv\\Scripts\\python.exe scripts\\telemetry_collector.py --source mavlink --seconds 30

Other code can use the samples directly:
    from telemetry_collector import FakeSource
    for sample in FakeSource().samples(hz=10, seconds=5):
        print(sample.altitude)

The fields match the telemetry_sample table in sql/schema.sql, plus armed and
flight_mode, which that table has no columns for yet. This script does not
touch the database.
"""

import argparse
import json
import math
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

STALE_AFTER_S = 1.0  # data older than this is marked 'stale'


@dataclass
class TelemetrySample:
    observed_at: str          # UTC time, ISO format
    position: list | None     # [north, east, down] in meters
    attitude: list | None     # orientation: [roll, pitch, yaw] in degrees
    velocity: list | None     # [north, east, down] in m/s
    altitude: float | None    # meters above the local origin (normally home)
    battery: float | None     # percent, None if unknown
    armed: bool | None        # are the motors armed?
    flight_mode: str | None   # e.g. 'GUIDED'
    validity: str             # 'valid', 'stale' (old data) or 'invalid' (missing data)
    frame: str = "NED"
    units: str = "m, m/s, deg, %"


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class FakeSource:
    """A pretend drone: climbs to 5 m while flying a circle."""

    def samples(self, hz=10, seconds=10):
        for i in range(int(hz * seconds)):
            t = i / hz
            angle = 0.5 * t
            climbing = t < 5
            alt = min(t, 5.0)
            yield TelemetrySample(
                observed_at=utc_now(),
                position=[round(3 * math.cos(angle), 3), round(3 * math.sin(angle), 3), -alt],
                attitude=[0.0, 0.0, round((math.degrees(angle) + 90) % 360, 2)],
                velocity=[round(-1.5 * math.sin(angle), 3), round(1.5 * math.cos(angle), 3),
                          -1.0 if climbing else 0.0],
                altitude=alt,
                battery=round(100 - 0.1 * t, 1),
                armed=True,
                flight_mode="FAKE",
                validity="valid",
            )
            time.sleep(1 / hz)


class MavlinkSource:
    """Reads a flight controller that speaks MAVLink (ArduPilot, PX4)."""

    def __init__(self, address="udpin:127.0.0.1:14550", timeout=30):
        from pymavlink import mavutil  # imported here so --source fake works without it
        self.mavutil = mavutil
        self.latest = {}  # message type -> (time received, message)

        print(f"Waiting for a flight controller on {address} ...")
        self.link = mavutil.mavlink_connection(address)
        deadline = time.monotonic() + timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise SystemExit(f"No flight controller found on {address} after {timeout} s. Is it running?")
            beat = self.link.recv_match(type="HEARTBEAT", blocking=True, timeout=remaining)
            # Ground stations send heartbeats too; skip anything that isn't an autopilot.
            if beat and beat.autopilot != mavutil.mavlink.MAV_AUTOPILOT_INVALID:
                break
        self.system = beat.get_srcSystem()
        self.component = beat.get_srcComponent()
        self.latest["HEARTBEAT"] = (time.monotonic(), beat)
        print(f"Connected to system {self.system}")

    def samples(self, hz=10, seconds=10):
        # Ask the flight controller to send the messages we need.
        m = self.mavutil.mavlink
        for msg_id in (m.MAVLINK_MSG_ID_LOCAL_POSITION_NED, m.MAVLINK_MSG_ID_ATTITUDE,
                       m.MAVLINK_MSG_ID_SYS_STATUS):
            self.link.mav.command_long_send(self.system, self.component, m.MAV_CMD_SET_MESSAGE_INTERVAL,
                                            0, msg_id, 1_000_000 / hz, 0, 0, 0, 0, 0)

        start = time.monotonic()
        for i in range(1, int(hz * seconds) + 1):
            self._receive_until(start + i / hz)
            yield self._build_sample()

    def _receive_until(self, deadline):
        wanted = ["HEARTBEAT", "LOCAL_POSITION_NED", "ATTITUDE", "SYS_STATUS"]
        while (remaining := deadline - time.monotonic()) > 0:
            msg = self.link.recv_match(type=wanted, blocking=True, timeout=remaining)
            if msg and msg.get_srcSystem() == self.system and msg.get_srcComponent() == self.component:
                self.latest[msg.get_type()] = (time.monotonic(), msg)

    def _build_sample(self):
        def get(name):
            return self.latest.get(name, (None, None))

        pos_time, pos = get("LOCAL_POSITION_NED")
        att_time, att = get("ATTITUDE")
        _, beat = get("HEARTBEAT")
        _, power = get("SYS_STATUS")

        if pos is None or att is None:
            validity = "invalid"
        elif time.monotonic() - min(pos_time, att_time) > STALE_AFTER_S:
            validity = "stale"
        else:
            validity = "valid"

        return TelemetrySample(
            observed_at=utc_now(),
            position=[round(v, 3) for v in (pos.x, pos.y, pos.z)] if pos else None,
            attitude=[round(math.degrees(v), 2) for v in (att.roll, att.pitch, att.yaw)] if att else None,
            velocity=[round(v, 3) for v in (pos.vx, pos.vy, pos.vz)] if pos else None,
            altitude=round(-pos.z, 3) if pos else None,  # NED: down is positive, so flip the sign
            battery=power.battery_remaining if power and power.battery_remaining >= 0 else None,
            armed=bool(beat.base_mode & self.mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED),
            flight_mode=self.mavutil.mode_string_v10(beat),
            validity=validity,
        )


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=["fake", "mavlink"], default="fake")
    ap.add_argument("--address", default="udpin:127.0.0.1:14550", help="MAVLink address")
    ap.add_argument("--hz", type=float, default=10, help="samples per second")
    ap.add_argument("--seconds", type=float, default=10, help="how long to collect")
    ap.add_argument("--out", type=Path, help="output file (default: telemetry_logs/<time>.jsonl)")
    args = ap.parse_args()
    if args.hz <= 0 or args.seconds <= 0:
        ap.error("--hz and --seconds must be greater than 0")

    source = FakeSource() if args.source == "fake" else MavlinkSource(args.address)
    out = args.out or Path("telemetry_logs") / f"{datetime.now():%Y%m%d_%H%M%S}_{args.source}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)

    count = 0
    with open(out, "w", encoding="utf-8") as f:
        try:
            for s in source.samples(args.hz, args.seconds):
                f.write(json.dumps(asdict(s)) + "\n")
                count += 1
                print(f"{s.validity:<7} alt={s.altitude} pos={s.position} vel={s.velocity} "
                      f"att={s.attitude} mode={s.flight_mode} armed={s.armed}")
        except KeyboardInterrupt:
            print("Stopped early.")
    print(f"\nSaved {count} samples to {out}")


if __name__ == "__main__":
    main()