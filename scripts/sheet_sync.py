"""
scripts/sheet_sync.py — two-way mirror between outreach.db and a Google Sheet.

Zero cost: uses the already-authenticated gws CLI (no new keys, no SaaS).
The Sheet lives inside a configured Drive sandbox folder only.

Commands:
  python3 scripts/sheet_sync.py push     # DB -> Sheet (every lead, dedup flag).
                                          # Preserves your ACTION/NOTE edits.
  python3 scripts/sheet_sync.py pull     # Sheet -> DB. ONLY applies the safe
                                          # action whitelist. Never sends.
  python3 scripts/sheet_sync.py init     # one-time: create the Sheet in the
                                          # sandbox folder, store id in config.

SAFETY CONTRACT (do not weaken):
- pull NEVER sets a lead/draft to a sending state. Its only verbs are
  skip / hold / release. A stray spreadsheet edit can stop or park an
  email; it can never cause one. "approve -> send" stays in the
  in-session approval gate by design.
"""
import json
import pathlib
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from scripts.lib.emailtext import country_code_for_city

ROOT = pathlib.Path(__file__).resolve().parents[1]
import os as _os
DB = (pathlib.Path(_os.environ["OUTREACH_DB"])
      if _os.environ.get("OUTREACH_DB") else ROOT / "data" / "outreach.db")
SHEET_CFG = ROOT / "config" / "sheet.json"

# Drive sandbox folder. Sheet must live here. Set DRIVE_SANDBOX_FOLDER_ID in env.
SANDBOX_FOLDER_ID = _os.environ.get("DRIVE_SANDBOX_FOLDER_ID", "")
TAB = "Leads"

# Columns written to the sheet, in order. ACTION/NOTE are yours to edit;
# everything else is overwritten from the DB on every push.
HEADERS = [
    "LeadID", "Business", "City", "Country", "Niche", "Website", "Phone",
    "Email", "Status", "Reason", "WebRemark", "Hook", "Harvested", "DUP?",
    "Subject", "Message", "Approved?", "SentAt", "Replied",
    "ACTION", "NOTE", "APPLIED",
]
ACTION_COL = HEADERS.index("ACTION")   # 0-based
NOTE_COL = HEADERS.index("NOTE")
APPLIED_COL = HEADERS.index("APPLIED")


def _col(idx):
    """0-based column index -> A1 letter (single-letter range is enough here)."""
    return chr(ord("A") + idx)


LAST_COL = _col(len(HEADERS) - 1)       # right edge of the data grid
GRID = f"A1:{LAST_COL}100000"           # full sheet data range

# The ONLY actions pull will act on. Anything else (blank, typo, free text)
# is ignored — never destructive, never sending.
SAFE_ACTIONS = {"skip", "hold", "release"}
# Statuses pull is allowed to move a lead INTO. Note: no 'approved' / no
# send-causing status is reachable from the sheet, on purpose.
HOLD_STATUS = "hold"
SKIP_STATUS = "suppressed"
RELEASE_STATUS = "qualified"   # back into the normal funnel; still needs the
                               # in-session approve gate before anything sends.
NEVER_TOUCH = {"sent", "contacted", "replied"}  # already-acted leads are frozen


def _now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _gws(args, body=None, params=None):
    cmd = ["gws"] + args
    if params is not None:
        cmd += ["--params", json.dumps(params)]
    if body is not None:
        cmd += ["--json", json.dumps(body)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise RuntimeError(f"gws {' '.join(args)} failed: {r.stderr.strip() or r.stdout.strip()}")
    return r.stdout


def _cfg():
    if SHEET_CFG.exists():
        return json.loads(SHEET_CFG.read_text())
    return {}


def _save_cfg(c):
    SHEET_CFG.write_text(json.dumps(c, indent=2))


def _sheet_id():
    sid = _cfg().get("spreadsheet_id", "")
    if not sid:
        raise SystemExit(
            "no spreadsheet yet — run: python3 scripts/sheet_sync.py init"
        )
    return sid


# ---------- init: create sheet inside the sandbox folder ----------
def cmd_init():
    c = _cfg()
    if c.get("spreadsheet_id"):
        print(f"sheet already configured: {c['spreadsheet_id']}")
        return
    out = _gws(
        ["sheets", "spreadsheets", "create"],
        body={"properties": {"title": "Outreach - Lead Tracker"},
              "sheets": [{"properties": {"title": TAB}}]},
    )
    sid = json.loads(out)["spreadsheetId"]
    # Move it into the configured sandbox folder (and off My Drive root).
    meta = json.loads(_gws(["drive", "files", "get"],
                            params={"fileId": sid, "fields": "parents"}))
    prev = ",".join(meta.get("parents", []))
    _gws(["drive", "files", "update"],
         params={"fileId": sid, "addParents": SANDBOX_FOLDER_ID,
                 "removeParents": prev, "fields": "id,parents"})
    _save_cfg({"spreadsheet_id": sid, "tab": TAB})
    print(f"created + sandboxed sheet: {sid}")
    cmd_push()


# ---------- read current sheet (to preserve your ACTION/NOTE) ----------
def _read_sheet(sid):
    out = _gws(["sheets", "spreadsheets", "values", "get"],
               params={"spreadsheetId": sid, "range": f"{TAB}!{GRID}"})
    return json.loads(out).get("values", [])


def _existing_edits(rows):
    """lead_id -> (action, note, applied) from whatever is in the sheet now."""
    edits = {}
    for r in rows[1:]:  # skip header
        if not r or not r[0]:
            continue
        try:
            lid = int(str(r[0]).strip())
        except ValueError:
            continue
        action = (r[ACTION_COL].strip() if len(r) > ACTION_COL else "")
        note = (r[NOTE_COL] if len(r) > NOTE_COL else "")
        applied = (r[APPLIED_COL] if len(r) > APPLIED_COL else "")
        edits[lid] = (action, note, applied)
    return edits


# ---------- push: DB -> Sheet ----------
def _db_rows(con):
    con.row_factory = sqlite3.Row
    leads = con.execute("SELECT * FROM leads ORDER BY id").fetchall()
    biz_count, mail_count = {}, {}
    for l in leads:
        biz_count[(l["business"] or "").strip().lower()] = \
            biz_count.get((l["business"] or "").strip().lower(), 0) + 1
        e = (l["email"] or "").strip().lower()
        if e:
            mail_count[e] = mail_count.get(e, 0) + 1
    rows = []
    for l in leads:
        d = con.execute(
            "SELECT subject,body,status FROM drafts WHERE lead_id=? "
            "ORDER BY id DESC LIMIT 1", (l["id"],)).fetchone()
        s = con.execute(
            "SELECT sent_at FROM sends WHERE lead_id=? AND dry_run=0 "
            "ORDER BY sent_at DESC LIMIT 1", (l["id"],)).fetchone()
        e = (l["email"] or "").strip().lower()
        dup = "DUP" if (biz_count.get((l["business"] or "").strip().lower(), 0) > 1
                        or (e and mail_count.get(e, 0) > 1)) else ""
        rows.append({
            "id": l["id"],
            "cells": [
                l["id"], l["business"] or "", l["suburb"] or "",
                country_code_for_city(l["suburb"] or ""),
                l["niche"] or "", l["website"] or "", l["phone"] or "",
                l["email"] or "", l["status"] or "",
                l["reason"] or "",
                (l["remark"] if "remark" in l.keys() else "") or "",
                l["hook"] or "",
                (l["created_at"] or "")[:16],
                dup,
                (d["subject"] if d else ""),
                (d["body"] if d else ""),
                ("yes" if d and d["status"] == "approved" else
                 ("sent" if d and d["status"] == "sent" else "")),
                (s["sent_at"] if s else ""),
                ("yes" if l["status"] == "replied" else ""),
            ],
        })
    return rows


SMOKE = bool(_os.environ.get("OUTREACH_SMOKE"))


def cmd_push():
    con = sqlite3.connect(DB)
    if SMOKE:
        # Smoke mode: build the grid from the (scratch) DB to prove the logic,
        # but make ZERO network calls — never touch the real Google Sheet.
        values = [HEADERS] + [r["cells"] + ["", "", ""] for r in _db_rows(con)]
        con.close()
        print(f"push: [SMOKE] built {len(values)-1} rows, no live sheet write")
        return
    sid = _sheet_id()
    edits = _existing_edits(_read_sheet(sid))
    values = [HEADERS]
    for r in _db_rows(con):
        a, n, ap = edits.get(r["id"], ("", "", ""))
        values.append(r["cells"] + [a, n, ap])
    con.close()
    # Clear then write the whole grid so deletions/destatus reflect too.
    _gws(["sheets", "spreadsheets", "values", "clear"],
         params={"spreadsheetId": sid, "range": f"{TAB}!{GRID}"}, body={})
    _gws(["sheets", "spreadsheets", "values", "update"],
         params={"spreadsheetId": sid, "range": f"{TAB}!A1",
                 "valueInputOption": "RAW"},
         body={"values": values})
    print(f"push: {len(values)-1} leads -> sheet {sid}")


# ---------- pull: Sheet -> DB (safe whitelist only) ----------
def cmd_pull():
    if SMOKE:
        print("pull: [SMOKE] skipped, no live sheet read")
        return
    sid = _sheet_id()
    rows = _read_sheet(sid)
    if not rows:
        print("pull: empty sheet, nothing to do")
        return
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    applied, ignored = 0, 0
    write_back = []  # (row_index_1based, applied_text)
    for i, r in enumerate(rows[1:], start=2):
        if not r or not r[0]:
            continue
        try:
            lid = int(str(r[0]).strip())
        except ValueError:
            continue
        action = (r[ACTION_COL].strip().lower() if len(r) > ACTION_COL else "")
        if action not in SAFE_ACTIONS:
            if action:
                ignored += 1
            continue
        lead = con.execute("SELECT status FROM leads WHERE id=?",
                            (lid,)).fetchone()
        if not lead or lead["status"] in NEVER_TOUCH:
            continue  # frozen — never reverse an already-sent/contacted lead
        if action == "skip":
            con.execute("UPDATE leads SET status=?, reason=? WHERE id=?",
                        (SKIP_STATUS, "sheet: skip", lid))
            con.execute("UPDATE drafts SET status='cancelled' WHERE lead_id=? "
                        "AND status IN ('pending_approval','approved')", (lid,))
        elif action == "hold":
            con.execute("UPDATE leads SET status=?, reason=? WHERE id=?",
                        (HOLD_STATUS, "sheet: hold", lid))
            con.execute("UPDATE drafts SET status='cancelled' WHERE lead_id=? "
                        "AND status IN ('pending_approval','approved')", (lid,))
        elif action == "release":
            if lead["status"] in (HOLD_STATUS, SKIP_STATUS):
                con.execute("UPDATE leads SET status=?, reason=? WHERE id=?",
                            (RELEASE_STATUS, "sheet: release", lid))
            # release never approves/sends — lead re-enters the normal funnel
            # and still must pass the in-session approve gate.
        applied += 1
        write_back.append((i, f"{action} applied {_now()}"))
    con.commit()
    con.close()
    # Stamp APPLIED so you can see it took (idempotent: re-pull is harmless).
    for row_i, txt in write_back:
        _gws(["sheets", "spreadsheets", "values", "update"],
             params={"spreadsheetId": sid,
                     "range": f"{TAB}!{_col(APPLIED_COL)}{row_i}",
                     "valueInputOption": "RAW"},
             body={"values": [[txt]]})
    print(f"pull: {applied} safe action(s) applied, {ignored} non-whitelist "
          f"cell(s) ignored (no send possible from sheet)")


def _sheet_meta(sid):
    out = _gws(["sheets", "spreadsheets", "get"],
               params={"spreadsheetId": sid})
    d = json.loads(out)
    for s in d.get("sheets", []):
        if s["properties"]["title"] == TAB:
            return s["properties"]["sheetId"], s
    raise RuntimeError(f"tab {TAB} not found")


def _rgb(r, g, b):
    return {"red": r / 255, "green": g / 255, "blue": b / 255}


# Column pixel widths, in HEADERS order. Generous so nothing truncates.
# In HEADERS order: LeadID Business City Niche Website Phone Email Status
# Reason WebRemark Hook Harvested DUP? Subject Message Approved? SentAt
# Replied ACTION NOTE APPLIED
_WIDTHS = [62, 230, 105, 70, 85, 240, 130, 235, 125, 190, 300, 250, 130,
           58, 260, 430, 92, 150, 78, 92, 220, 170]

# Short columns get centered; the rest stay left-aligned for readability.
_CENTER_COLS = {"LeadID", "City", "Country", "Niche", "Status", "DUP?",
                "Approved?", "Replied", "ACTION", "APPLIED"}

# Brand-ish neutrals.
_HEADER_BG = _rgb(30, 41, 59)      # slate-800
_BAND_A = _rgb(255, 255, 255)
_BAND_B = _rgb(247, 249, 252)      # barely-there zebra
_INK = _rgb(31, 41, 55)            # near-black text for chips (high contrast)

# Status -> soft "chip" background. Bold dark ink is applied on top so each
# reads like a pill, not a flat fill.
_STATUS_COLORS = {
    "sent": _rgb(209, 250, 229),          # mint   — out the door
    "replied": _rgb(134, 239, 172),       # green  — hot
    "approved": _rgb(191, 219, 254),      # blue   — queued to send
    "qualified": _rgb(253, 230, 138),     # amber  — WAITING TO DRAFT (at risk)
    "awaiting_draft": _rgb(253, 230, 138),
    "drafted": _rgb(254, 243, 199),       # pale amber — drafted, not approved
    "pending_approval": _rgb(254, 243, 199),
    "no_email": _rgb(254, 215, 170),      # peach  — no way to reach
    "hold": _rgb(221, 214, 254),          # lavender — parked by you
    "suppressed": _rgb(226, 232, 240),    # grey   — out of funnel
    "blocked_compliance": _rgb(254, 202, 202),  # red — compliance drop
    "cancelled": _rgb(226, 232, 240),
}


def cmd_format():
    sid = _sheet_id()
    gid, sheet = _sheet_meta(sid)
    ncols = len(HEADERS)
    reqs = []

    # Wipe any prior banding / conditional rules so re-running is idempotent.
    for b in sheet.get("bandedRanges", []) or []:
        reqs.append({"deleteBanding": {"bandedRangeId": b["bandedRangeId"]}})
    for _ in sheet.get("conditionalFormats", []) or []:
        reqs.append({"deleteConditionalFormatRule": {"sheetId": gid,
                                                     "index": 0}})

    # Freeze the header row + the LeadID/Business columns.
    reqs.append({"updateSheetProperties": {
        "properties": {"sheetId": gid,
                       "gridProperties": {"frozenRowCount": 1,
                                          "frozenColumnCount": 2,
                                          "hideGridlines": True}},
        "fields": "gridProperties.frozenRowCount,"
                  "gridProperties.frozenColumnCount,"
                  "gridProperties.hideGridlines"}})

    # Base look for the whole table: clean font, comfortable vertical centering.
    reqs.append({"repeatCell": {
        "range": {"sheetId": gid, "startRowIndex": 1, "startColumnIndex": 0,
                  "endColumnIndex": ncols},
        "cell": {"userEnteredFormat": {
            "verticalAlignment": "MIDDLE",
            "textFormat": {"fontFamily": "Roboto", "fontSize": 10,
                           "foregroundColor": _INK},
            "padding": {"top": 2, "bottom": 2, "left": 10, "right": 10}}},
        "fields": "userEnteredFormat(verticalAlignment,textFormat,padding)"}})

    # Header row: deep slate, white bold, centered, taller.
    reqs.append({"repeatCell": {
        "range": {"sheetId": gid, "startRowIndex": 0, "endRowIndex": 1,
                  "startColumnIndex": 0, "endColumnIndex": ncols},
        "cell": {"userEnteredFormat": {
            "backgroundColor": _HEADER_BG,
            "horizontalAlignment": "CENTER",
            "verticalAlignment": "MIDDLE",
            "padding": {"top": 2, "bottom": 2, "left": 10, "right": 10},
            "textFormat": {"foregroundColor": _rgb(255, 255, 255),
                           "fontFamily": "Roboto", "bold": True,
                           "fontSize": 11}}},
        "fields": "userEnteredFormat(backgroundColor,horizontalAlignment,"
                  "verticalAlignment,padding,textFormat)"}})
    reqs.append({"updateDimensionProperties": {
        "range": {"sheetId": gid, "dimension": "ROWS",
                  "startIndex": 0, "endIndex": 1},
        "properties": {"pixelSize": 42}, "fields": "pixelSize"}})
    # Roomier data rows.
    reqs.append({"updateDimensionProperties": {
        "range": {"sheetId": gid, "dimension": "ROWS",
                  "startIndex": 1, "endIndex": 1000},
        "properties": {"pixelSize": 32}, "fields": "pixelSize"}})

    # Column widths.
    for i, w in enumerate(_WIDTHS):
        reqs.append({"updateDimensionProperties": {
            "range": {"sheetId": gid, "dimension": "COLUMNS",
                      "startIndex": i, "endIndex": i + 1},
            "properties": {"pixelSize": w}, "fields": "pixelSize"}})

    # Hide everything past the real columns for a clean right edge.
    reqs.append({"updateDimensionProperties": {
        "range": {"sheetId": gid, "dimension": "COLUMNS",
                  "startIndex": ncols, "endIndex": 26},
        "properties": {"hiddenByUser": True}, "fields": "hiddenByUser"}})

    # Center the short columns; leave text columns left-aligned.
    for name in _CENTER_COLS:
        c = HEADERS.index(name)
        reqs.append({"repeatCell": {
            "range": {"sheetId": gid, "startRowIndex": 1,
                      "startColumnIndex": c, "endColumnIndex": c + 1},
            "cell": {"userEnteredFormat": {"horizontalAlignment": "CENTER"}},
            "fields": "userEnteredFormat.horizontalAlignment"}})

    # Wrap the long text columns (Reason, Subject, Note).
    for col in (HEADERS.index("Reason"), HEADERS.index("WebRemark"),
                HEADERS.index("Hook"), HEADERS.index("Subject"),
                HEADERS.index("Message"), HEADERS.index("NOTE")):
        reqs.append({"repeatCell": {
            "range": {"sheetId": gid, "startRowIndex": 1,
                      "startColumnIndex": col, "endColumnIndex": col + 1},
            "cell": {"userEnteredFormat": {"wrapStrategy": "WRAP",
                                           "verticalAlignment": "MIDDLE"}},
            "fields": "userEnteredFormat(wrapStrategy,verticalAlignment)"}})

    # Subtle zebra banding (NO header color — that bug darkened row 2).
    reqs.append({"addBanding": {"bandedRange": {
        "range": {"sheetId": gid, "startRowIndex": 1,
                  "startColumnIndex": 0, "endColumnIndex": ncols},
        "rowProperties": {
            "firstBandColorStyle": {"rgbColor": _BAND_A},
            "secondBandColorStyle": {"rgbColor": _BAND_B}}}}})

    # Status cell as a bold "chip" coloured by value (amber = waiting to draft).
    status_col = HEADERS.index("Status")
    for val, color in _STATUS_COLORS.items():
        reqs.append({"addConditionalFormatRule": {"index": 0, "rule": {
            "ranges": [{"sheetId": gid, "startRowIndex": 1,
                        "startColumnIndex": status_col,
                        "endColumnIndex": status_col + 1}],
            "booleanRule": {
                "condition": {"type": "TEXT_EQ",
                              "values": [{"userEnteredValue": val}]},
                "format": {"backgroundColor": color,
                           "textFormat": {"bold": True,
                                          "foregroundColor": _INK}}}}}})

    # DUP? = red chip so duplicates are impossible to miss.
    dup_col = HEADERS.index("DUP?")
    reqs.append({"addConditionalFormatRule": {"index": 0, "rule": {
        "ranges": [{"sheetId": gid, "startRowIndex": 1,
                    "startColumnIndex": dup_col,
                    "endColumnIndex": dup_col + 1}],
        "booleanRule": {
            "condition": {"type": "TEXT_EQ",
                          "values": [{"userEnteredValue": "DUP"}]},
            "format": {"backgroundColor": _rgb(248, 113, 113),
                       "textFormat": {"bold": True,
                                      "foregroundColor": _rgb(255, 255, 255)}}}}}})

    # A filter on the header so you can sort/slice online.
    reqs.append({"setBasicFilter": {"filter": {
        "range": {"sheetId": gid, "startRowIndex": 0,
                  "startColumnIndex": 0, "endColumnIndex": ncols}}}})

    _gws(["sheets", "spreadsheets", "batchUpdate"],
         params={"spreadsheetId": sid}, body={"requests": reqs})
    print(f"format: applied {len(reqs)} styling ops to {TAB}")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "push"
    if cmd == "init":
        cmd_init()
        cmd_format()
    elif cmd == "push":
        cmd_push()
    elif cmd == "pull":
        cmd_pull()
    elif cmd == "format":
        cmd_format()
    else:
        raise SystemExit("usage: sheet_sync.py [init|push|pull|format]")


if __name__ == "__main__":
    main()
