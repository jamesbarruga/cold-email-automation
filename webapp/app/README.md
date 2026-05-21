# Outreach Cockpit (local, read-only)

A small browser cockpit wired to the live outreach SQLite database. Runs on
localhost only. Like n8n: one command, opens in the browser.

## Run

```bash
cd webapp/app
./run.sh                 # -> http://localhost:8787
PORT=9000 ./run.sh       # custom port
```

Ctrl+C to stop. The live operation (n8n workflows, scripts, sends) is
never touched — this only opens a window onto the same database.

## Safety guarantees

- The SQLite connection is opened `file:...?mode=ro`. SQLite itself rejects
  any write at the C layer.
- There is not one write / UPDATE / INSERT path in `server.py`, and no
  mutating routes. POST/PUT/DELETE return 405.
- The app cannot approve or send. Approve/send happens only in the deliberate
  in-session drafting step — the Approval screen's buttons are disabled here.
- A spreadsheet/app edit can stop a send, never start one. Write-back
  (skip/hold/release) is a separate, reviewed future pass.

## Honest data, never decorative

Every panel is either live from `outreach.db` or visibly marked a placeholder
(greyed, non-interactive, `demo - no backend` pill, hover tooltip explaining
why). Nothing fake is shown as real.

Strict zone — the Approval compliance strip: a check is either truly computed
(green/amber/red) or an unmistakable hatched NOT VERIFIED chip. It never shows
a glanceable green it can't back.

| Live now | Placeholder (pipeline has no data yet) |
|---|---|
| status counts, funnel, daily cap, country/city | sparklines, KPI deltas |
| leads table, lead facts, web remark | per-lead timeline, audit log |
| approval queue + exact draft (subject/body) | source-evidence artifacts |
| compliance: published-email, not-suppressed, regulated-vertical, daily-cap | compliance: legal-basis, opt-out footer, relevance |
| outstanding, weak-web, replies (empty), pilot.json settings | draft revisions/SHA, reply classifier, Gmail OAuth |

## Flip a placeholder to live later

When the pipeline starts storing the missing data, set its key to `true`
in `data.jsx` -> `window.WIRED`, and feed it from `server.py`'s
`build_snapshot()`. One source of truth.

## Files

- `index.html` — app shell (loads React + Babel from CDN, no build step)
- `server.py` — read-only data server (stdlib only)
- `data.jsx` — WIRED registry, Mock treatment, honesty bar
- `components.jsx` `screens/*.jsx` `styles.css` — the design
