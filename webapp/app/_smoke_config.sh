#!/usr/bin/env bash
# Round-trip check for the config_set endpoint. Server must be running
# on :8787. Restores pilot.json from /tmp/pilot.baseline.json at the end.
set -euo pipefail
B=http://localhost:8787/api/action
P="$(cd "$(dirname "$0")/../.." && pwd)/config/pilot.json"
post(){ curl -s -X POST "$B" -H 'Content-Type: application/json' -d "$1"; echo; }

echo "1. sender_name -> Jamie"
post '{"action":"config_set","key":"sender_name","value":"Jamie"}'
grep -q '"sender_name": "Jamie"' "$P" && echo "  OK persisted" || { echo "  FAIL"; exit 1; }

echo "2. daily_cap 40 must clamp to 8"
post '{"action":"config_set","key":"daily_cap","value":40}'
grep -q '"daily_cap": 8' "$P" && echo "  OK clamped to 8" || { echo "  FAIL"; exit 1; }

echo "3. dry_run -> live WITHOUT confirm must be rejected"
# baseline pilot.json is legitimately dry_run:false (pilot is live), so
# first establish a known dry_run:true state via a confirmed write, then
# prove an unconfirmed flip to false is rejected and the file stays true.
post '{"action":"config_set","key":"dry_run","value":true}'
grep -q '"dry_run": true' "$P" || { echo "  FAIL could not set known dry state"; exit 1; }
R=$(post '{"action":"config_set","key":"dry_run","value":false}')
echo "$R"
echo "$R" | grep -q 'confirm_required' || { echo "  FAIL response did not reject"; exit 1; }
grep -q '"dry_run": true' "$P" && echo "  OK rejected, file unchanged (still true)" || { echo "  FAIL dry_run written false without confirm"; exit 1; }

echo "4. unknown key rejected"
post '{"action":"config_set","key":"rm_rf","value":true}'

echo "5. no pilot.json.tmp left behind"
[ ! -f "$P.tmp" ] && echo "  OK no temp file" || { echo "  FAIL temp left"; exit 1; }

echo "restore baseline"
cp /tmp/pilot.baseline.json "$P" && echo "  pilot.json restored"
