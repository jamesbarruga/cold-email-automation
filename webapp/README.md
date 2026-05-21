# Outreach web app — design sandbox

This folder is the home for the web UI. Design and iterate freely here.
Nothing in this folder runs the live operation, so you can't break it
from here.

## Prototype against the snapshot, not the live DB

`snapshot.json` is a static, read-only export of the real data in the
exact shape the UI should render (regenerate anytime with
`python3 webapp/make_snapshot.py` — that script is read-only and never
writes the database). Build the whole UI against this file first. No DB
connection needed to design.

## The one rule that protects the working operation

When the UI eventually writes back to the real system, it MUST respect
this invariant — it's the same safety the rest of the system already
enforces:

- The UI may **read** everything.
- The UI may set a lead to **skip / hold / release** (stop or park —
  always reversible, can never cause an email).
- The UI must **NEVER** set a draft to `approved` or `sent` on its own.
  A real send only ever happens through the deliberate human approve
  step. A spreadsheet/app edit can stop an outgoing email; it can never
  start one. Keep that asymmetry in the UX — approving is a distinct,
  intentional action, never a side effect of editing.

Until write-back is built and reviewed, treat the app as **read-only +
skip/hold/release only**.

## Data shape (per lead, from snapshot.json)

`id, business, city, niche, website, phone, email, status, reason,
remark, hook, harvested, draft_subject, draft_body, draft_status,
sent_at`

Status lifecycle (drive the color system off this):
`new → qualified → drafted → approved → sent → replied`, plus side
states `no_email`, `blocked_compliance`, `suppressed`, `hold`,
`cancelled`. `qualified` = waiting, the "don't lose this" state.

`remark` = a note on the prospect's web presence (weak/no site = a
future upsell list — surface it as its own view, not buried).

## Suggested screens (starting point, push back on it)

1. Dashboard — pipeline counts by status, city, country at a glance.
2. Leads table — color-coded status chips, dedup highlight, filter/sort
   by city/country/status/niche.
3. Lead detail — everything about one business incl. the exact email
   that will send (subject + full body).
4. Approve flow — today's drafts, each showing business + exact send +
   recipient; approve all / skip / hold. Must feel deliberate and safe.
5. Weak-web-presence view — the future sales list.
6. Outstanding view — qualified-but-not-yet-drafted, so nothing is ever
   silently lost.

Calm, modern, premium internal-tool feel. Fast, lightweight. The approve
check should work on a phone.
