#!/bin/bash
# harvest_chain.sh — the heavy daily chain, run DETACHED by n8n WF1.
#
# n8n's Code node spawns this and returns instantly (the browser scrape takes
# minutes; running it inside n8n trips the task-runner heartbeat). Each step
# is self-guarded (scripts/lib/runner.py) so a failure Telegram-alerts James.
# Logs to data/harvest_chain.log so a run is inspectable after the fact.
#
# Concurrency lock: harvest opens a persistent Chrome profile — two at once
# corrupts it. mkdir is atomic; a run older than 30 min is treated as stale.

cd "${PROJECT_DIR:-$(cd "$(dirname "$0")/.." && pwd)}" || exit 1

LOG="data/harvest_chain.log"
LOCK="data/.harvest_chain.lock"

# stale-lock recovery: if the lock dir exists but is >30 min old, reclaim it
if [ -d "$LOCK" ]; then
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +30 2>/dev/null)" ]; then
    echo "$(date '+%F %T') stale lock (>30m), reclaiming" >> "$LOG"
    rm -rf "$LOCK"
  fi
fi

if ! mkdir "$LOCK" 2>/dev/null; then
  echo "$(date '+%F %T') chain already running (lock held) — skip" >> "$LOG"
  exit 0
fi
trap 'rm -rf "$LOCK"' EXIT

echo "=== chain start $(date '+%F %T') ===" >> "$LOG"

# -u = unbuffered: progress streams to the log in real time so a scheduled,
# detached run is observable (and a real hang is distinguishable from "slow").
# A stage timeout caps any single step so one stuck site can't dead-run for
# the whole window — harvest gets 12 min, the rest are quick.
_run() { # _run <timeout_secs> <script> [args...]
  local t="$1"; shift
  if command -v timeout >/dev/null 2>&1; then
    timeout "$t" python3 -u "$@" >> "$LOG" 2>&1
  else
    python3 -u "$@" >> "$LOG" 2>&1
  fi
  local rc=$?
  [ $rc -eq 124 ] && echo "$(date '+%F %T') $2 TIMED OUT after ${t}s" >> "$LOG"
  return 0  # never abort the chain; each step is self-guarded + logged
}

_run 720 scripts/harvest.py
_run 300 scripts/enrich_emails.py
_run 120 scripts/qualify.py

# Mirror fresh leads to the Google Sheet. Best-effort: a Sheets/network
# failure must never fail the harvest chain (the sheet is the dashboard only).
# Uses the SAME timeout-guard as _run (macOS has no `timeout` command — a
# bare `timeout` here silently skipped the push on every scheduled run).
_run 120 scripts/sheet_sync.py push

echo "=== chain done  $(date '+%F %T') ===" >> "$LOG"
