#!/usr/bin/env bash
# Full simulator -> database pipeline in one command:
#   1. show the database before the run
#   2. run a race in the AI Grand Prix simulator (Elodin + Betaflight SITL)
#   3. find the new run (newest betaflight_dbNNN) and export it to CSV
#   4. import it into the team database with scripts/import_sim_run.py
#   5. show the database after the run, and the new session
#
#   scripts/sim_pipeline.sh              # 3D editor window; closes by itself after the [RACE] line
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
SIM_PROCS='elodin (editor|run) sim/main.py|elodin render-server|sim/main.py|betaflight_SITL'
sim_pids() { pgrep -f "$SIM_PROCS" 2>/dev/null | sort || true; }

# --- simulator process handling -------------------------------------------
# The sim runs in its own process group; on the way out we stop that group and
# every sim process that was not already running before this script started.
SIM_PID=""; TAIL_PID=""; LOG=""; PIDS_BEFORE=""; INTS=0
new_sim_pids() { comm -13 <(printf '%s\n' "$PIDS_BEFORE") <(sim_pids) | grep . || true; }
sim_alive() {
    if [[ -n "$SIM_PID" ]] && kill -0 -- "-$SIM_PID" 2>/dev/null; then return 0; fi
    [[ -n "$(new_sim_pids)" ]]
}
stop_sim() {
    local pids i
    if [[ -n "$SIM_PID" ]]; then kill -INT -- "-$SIM_PID" 2>/dev/null || true; fi
    pids="$(new_sim_pids)"
    if [[ -n "$pids" ]]; then kill -INT $pids 2>/dev/null || true; fi
    for i in 1 2 3 4 5 6 7 8 9 10; do
        sim_alive || break
        sleep 0.5 || true
    done
    if sim_alive; then
        echo "Simulator did not stop within 5 s; killing what is left."
        if [[ -n "$SIM_PID" ]]; then kill -9 -- "-$SIM_PID" 2>/dev/null || true; fi
        pids="$(new_sim_pids)"
        if [[ -n "$pids" ]]; then kill -9 $pids 2>/dev/null || true; fi
    fi
    if [[ -n "$SIM_PID" ]]; then wait "$SIM_PID" 2>/dev/null || true; fi
    SIM_PID=""
}
stop_tail() {
    if [[ -n "$TAIL_PID" ]]; then
        sleep 0.3 || true
        kill "$TAIL_PID" 2>/dev/null || true; wait "$TAIL_PID" 2>/dev/null || true
        TAIL_PID=""
    fi
}
cleanup() {
    trap - INT
    if [[ -n "$SIM_PID" || -n "$(new_sim_pids)" ]]; then stop_sim; fi
    stop_tail
    if [[ -n "$LOG" ]]; then rm -f "$LOG"; fi
}
on_int() {
    INTS=$((INTS + 1))
    if (( INTS >= 2 )); then
        echo; echo "Second Ctrl-C: stopping the simulator and quitting."
        cleanup; exit 130
    fi
    echo; echo "Ctrl-C: stopping the simulator (press Ctrl-C again to quit immediately)..."
}
trap cleanup EXIT
trap 'cleanup; exit 143' TERM HUP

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
    if [[ "$MODE" == "editor" ]]; then
        grace=5
        echo "The 3D editor opens. It closes by itself about 5 s after the [RACE] line."
    else
        grace=2
    fi
    echo "(Ctrl-C once stops the race early; twice quits.)"
    PIDS_BEFORE="$(sim_pids)"
    LOG="$(mktemp -t airgent-race.XXXXXX)"
    tail -n +1 -f "$LOG" &
    TAIL_PID=$!
    trap on_int INT
    set -m                                  # give the sim its own process group
    (
        cd "$SIM"
        source .venv/bin/activate
        if [[ "$MODE" == "editor" ]]; then exec elodin editor sim/main.py
        else exec elodin run sim/main.py; fi
    ) < /dev/null > "$LOG" 2>&1 &
    SIM_PID=$!
    set +m

    race_at=""; reason=""; deadline=$((SECONDS + 180))
    while :; do
        if (( INTS > 0 )); then reason="interrupted"; break; fi
        if ! kill -0 "$SIM_PID" 2>/dev/null; then reason="exited"; break; fi
        if [[ -z "$race_at" ]] && grep -q '\[RACE\]' "$LOG"; then race_at=$SECONDS; fi
        if [[ -n "$race_at" ]] && (( SECONDS - race_at >= grace )); then reason="finished"; break; fi
        if (( SECONDS >= deadline )); then reason="timeout"; break; fi
        sleep 0.5 || true
    done
    if (( INTS > 0 )); then reason="interrupted"; fi
    [[ "$reason" == "finished" ]] && echo "Race finished; stopping the simulator..."
    stop_sim
    stop_tail
    trap - INT

    echo
    race_line="$(grep '\[RACE\]' "$LOG" || true)"
    if [[ "$reason" == "timeout" ]]; then
        echo "No [RACE] line after 3 minutes: stopped the simulator. Nothing was imported." >&2
        exit 1
    fi
    if [[ -z "$race_line" ]]; then
        echo "The simulator stopped ($reason) before the race finished (no [RACE] line). Nothing was imported." >&2
        exit 1
    fi
    echo "$race_line"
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
