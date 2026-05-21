# JoNeX Outreach — n8n Workflow Directory

## Why there is no wf2_qualify.json

WF2 (Qualify) is intentionally merged into WF1 (Harvest). Running `qualify.py` immediately after `harvest.py` in the same workflow execution is more reliable than a separate schedule:

- No timing gap where raw leads sit unqualified and could be picked up prematurely by WF3.
- Single failure surface — if harvest fails, qualify is never called (correct behaviour).
- Simpler ops: one workflow to enable, one to monitor, one execution log to check.

The `qualify.py` script is the last Execute Command node in `wf1_harvest.json`.

---

## Workflow summary

| File | Name | Schedule | What it does |
|---|---|---|---|
| `wf1_harvest.json` | WF1 Harvest | Daily 06:00 | Scrape → qualify |
| `wf3_draft_gate.json` | WF3 Draft + Approve | Daily 06:30 + Telegram callback | Draft → notify James → apply decision |
| `wf4_send_followup.json` | WF4 Send + Followup | Every 30min 09–16, daily 17:00 | Send → reply scan → followup → report |

---

## Import instructions

1. Open n8n at http://localhost:5678
2. Go to Workflows → Import from File
3. Import each `.json` file in this directory
4. Configure the Telegram Trigger node in WF3 with your bot's webhook (Settings → Credentials → Telegram API)
5. Enable all three workflows

---

## Safety notes

- ALL Telegram sends go through `python3 scripts/report.py` via Execute Command nodes — never via n8n's native Telegram node.
- The private-chat guard in `report.py` enforces `TELEGRAM_CHAT_ID == 8527130641` (private @JamesB_Dev).
- `TELEGRAM_BLOCKED_CHAT_ID = -1003898008538` (JoNeX Clients group) is hard-blocked at the script level.
- WF3 also includes a Code node that verifies the Telegram callback `chat_id == 8527130641` before applying any approve/skip decision.
- `DRY_RUN=true` in `config/pilot.json` means send.py logs but never actually sends during the pilot phase.

## n8n host
Automation runs ONLY on James's local Mac n8n at http://localhost:5678. Never the JoNeX-hosted n8n. Imported workflows stay inactive until the GO-LIVE checklist passes.
