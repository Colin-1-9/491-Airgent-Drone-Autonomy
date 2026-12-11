#!/usr/bin/env bash
# Full simulator -> database pipeline in one command:
#   1. show the database before the run
#   2. run a race in the AI Grand Prix simulator (Elodin + Betaflight SITL)
#   3. find the new run (newest betaflight_dbNNN) and export it to CSV
#   4. import it into the team database with scripts/import_sim_run.py
#   5. show the database after the run, and the new session
#
#   scripts/sim_pipeline.sh              # 3D editor window; close it after the [RACE] line
#   scripts/sim_pipeline.sh --headless   # no window; stops by itself after the race
#   scripts/sim_pipeline.sh --skip-race  # don't fly: export + import the newest existing run
#
# It loads .env and uses the right virtual environments by itself, so it works
# from a fresh terminal. The import only inserts; it never deletes anything.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SIM="$ROOT/sim/ai-grand-prix"
DB="$ROOT/scripts/db.sh"
MODE="editor"
case "${1:-}" in
    --headless) MODE="headless" ;;
    --skip-race) MODE="skip" ;;
    "") ;;
    *) echo "usage: $0 [--headless | --skip-race]" >&2; exit 2 ;;
esac

step() { printf '\n\033[1m== %s\033[0m\n' "$*"; }
newest_run() { (cd "$SIM" && ls -d betaflight_db[0-9][0-9][0-9] 2>/dev/null | sort | tail -1); }
SIM_PROCS='elodin render-server|ai-grand-prix/sim/main.py|sim/main.py run|betaflight_SITL'
sim_pids() { pgrep -f "$SIM_PROCS" 2>/dev/null | sort || true; }

[[ -d "$SIM" ]] || { echo "Simulator not found at $SIM (see README, step 3)." >&2; exit 1; }
[[ -f "$HOME/.cargo/env" ]] && source "$HOME/.cargo/env"
command -v elodin >/dev/null 2>&1 || { echo "elodin not found on PATH (see README, step 3)." >&2; exit 1; }

step "1/5 Database before the run"
"$DB" -f sql/counts.sql

before="$(newest_run)"
if [[ "$MODE" != "skip" ]]; then
    step "2/5 Running a race in the simulator ($MODE)"
    # A simulator left over from an earlier run holds port 2240 and the new race cannot start.
    if lsof -nP -iTCP:2240 -sTCP:LISTEN >/dev/null 2>&1; then
        echo "Port 2240 is in use: a simulator from an earlier run is still running." >&2
        pgrep -fl "$SIM_PROCS" >&2 || true
        echo "Stop it, then run this again:  pkill -f 'elodin render-server'; pkill -f 'sim/main.py'; pkill -f betaflight_SITL" >&2
        exit 1
    fi
    pids_before="$(sim_pids)"
    log="$(mktemp -t airgent-race.XXXXXX)"
    (
        cd "$SIM"
        source .venv/bin/activate
        if [[ "$MODE" == "editor" ]]; then
            echo "The 3D editor opens. Close its window after the [RACE] line appears."
            exec elodin editor sim/main.py
        else
            exec elodin run sim/main.py
        fi
    ) > >(tee "$log") 2>&1 &
    pid=$!
    # Headless runs never exit on their own: stop after the [RACE] line (or 3 minutes).
    for _ in $(seq 1 180); do
        kill -0 "$pid" 2>/dev/null || break
        if [[ "$MODE" == "headless" ]] && grep -q '\[RACE\]' "$log"; then
            sleep 2; kill -INT "$pid" 2>/dev/null || true; break
        fi
        sleep 1
    done
    if [[ "$MODE" == "headless" ]] && kill -0 "$pid" 2>/dev/null; then kill -INT "$pid" 2>/dev/null || true; fi
    wait "$pid" 2>/dev/null || true
    # Stop anything this run started that is still alive (render-server, sim, Betaflight SITL).
    sleep 2
    leftover="$(comm -13 <(echo "$pids_before") <(sim_pids))"
    if [[ -n "$leftover" ]]; then
        kill -INT $leftover 2>/dev/null || true; sleep 3
        leftover="$(comm -13 <(echo "$pids_before") <(sim_pids))"
        [[ -n "$leftover" ]] && { kill -9 $leftover 2>/dev/null || true; }
    fi
    grep '\[RACE\]' "$log" || echo "(no [RACE] line: the race may not have finished)"
    rm -f "$log"
else
    step "2/5 Skipping the race (--skip-race)"
fi

run="$(newest_run)"
[[ -n "$run" ]] || { echo "No betaflight_dbNNN run folder found in $SIM." >&2; exit 1; }
if [[ "$MODE" != "skip" && "$run" == "$before" ]]; then
    echo "The simulator did not create a new run folder (newest is still $run)." >&2; exit 1
fi

step "3/5 Exporting $run to CSV"
export_dir="$SIM/dbs/$run-csv"
if [[ -f "$export_dir/drone.csv" ]]; then
    echo "Already exported: dbs/$run-csv"
else
    (cd "$SIM" && elodin-db export "$run" --format csv --flatten --join -o "dbs/$run-csv")
fi
ls -lh "$export_dir"

step "4/5 Importing $run into the database"
"$ROOT/.venv/bin/python" "$ROOT/scripts/import_sim_run.py" "$export_dir"

step "5/5 Database after the run"
"$DB" -f sql/counts.sql
"$DB" -f sql/latest_session.sql
