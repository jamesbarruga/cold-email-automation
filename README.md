# Cold Email Automation Pipeline

Production cold outreach system I built for JoNeX Agency. Pulls leads from
configured sources, enriches each contact, generates a personalized cold
email, surfaces it to Telegram for a yes/no, drafts approved messages into
Gmail, and tracks the lifecycle in SQLite.

## What it does

- Harvests local business leads (Google Maps via Playwright) from a rotating
  list of cities, with a per-city cooldown so the same area isn't burned out.
- Enriches each lead with public website + email lookup, then runs a
  compliance gate (email present, not already contacted, not on the
  suppression list).
- Writes a queue of qualified leads for a personalized drafting step that
  pulls a hook from the business's own site.
- Pushes each draft through a Telegram approve/skip gate before anything
  reaches a real inbox. Approved drafts land in Gmail as drafts — a human
  still hits send.
- Scans Gmail for replies, marks bounces and opt-outs, queues follow-ups
  after a configurable delay, and posts a daily summary to a private chat.

## Why it's built this way

Cold email at scale tends to fail two ways: low-quality personalization, or
accidentally blasting bad data. This pipeline keeps a human on every send
while automating the parts that don't need judgment — research, drafting,
queueing. The Telegram gate is the explicit safety surface: nothing goes
out without a button tap.

## Stack

- Python 3 — data pipeline, draft generation, Gmail integration
- n8n — orchestration (three workflows: harvest, draft+approve, send+followup)
- Telegram Bot API — approval gate and operator notifications
- Gmail API (via the `gws` CLI) — draft creation and reply scanning
- SQLite — lead state, send tracking, suppression list
- Playwright — lead research and page scraping

## Layout

```
config/       configuration (cities, pilot caps, sheet target)
scripts/      pipeline scripts (harvest, qualify, draft, send, followup, ...)
scripts/lib/  shared library (compliance, throttle, location, email finder)
n8n/          three workflow JSON exports (importable into a local n8n)
tests/        pytest suite
webapp/app/   tiny local read-only cockpit on top of the SQLite database
```

## Local setup

```bash
cp .env.example .env          # fill in your bot token and chat id
pip install -r requirements.txt
python3 scripts/db_init.py    # creates data/outreach.db
```

To try the cockpit:

```bash
cd webapp/app && ./run.sh     # opens http://localhost:8787
```

The cockpit opens the database in read-only mode at the SQLite layer, so it
cannot mutate anything even if a route tried.

## Workflows

Import the JSON files under `n8n/` into a local n8n instance. Set
`PROJECT_DIR` in the n8n environment to the absolute path of this repo so
the executeCommand nodes can find the scripts.

- `wf1_harvest.json` — daily harvest + qualify.
- `wf3_draft_gate.json` — daily draft export + Telegram approve/skip.
- `wf4_send_followup.json` — windowed send + end-of-day reply scan + summary.

## Tests

```bash
pytest -q
```

## License

MIT — see [LICENSE](LICENSE).
