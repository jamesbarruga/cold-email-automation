"""
tests/test_draft_io.py — TDD roundtrip for draft.py export/import handoff.

Runs entirely in tmp_path; touches no real DB or data/ files.
Uses OUTREACH_DB env var so draft.py reads/writes the temp DB.
"""

import json, os, pathlib, sqlite3, subprocess, sys
import pytest

PROJECT = pathlib.Path(__file__).resolve().parents[1]

SCHEMA = """
CREATE TABLE IF NOT EXISTS leads (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  business TEXT NOT NULL,
  website TEXT,
  email TEXT,
  phone TEXT,
  suburb TEXT,
  niche TEXT,
  hook TEXT,
  offer TEXT,
  status TEXT NOT NULL DEFAULT 'new',
  reason TEXT,
  created_at TEXT DEFAULT (datetime('now')),
  UNIQUE(business, suburb)
);
CREATE TABLE IF NOT EXISTS drafts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lead_id INTEGER NOT NULL REFERENCES leads(id),
  subject TEXT NOT NULL,
  body TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending_approval',
  created_at TEXT DEFAULT (datetime('now'))
);
"""


def _make_db(path: pathlib.Path) -> sqlite3.Connection:
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.commit()
    return con


def _run_draft(subcommand: str, db_path: pathlib.Path, tmp_path: pathlib.Path) -> subprocess.CompletedProcess:
    """Run draft.py <subcommand> with OUTREACH_DB pointing at db_path."""
    env = os.environ.copy()
    env["OUTREACH_DB"] = str(db_path)
    return subprocess.run(
        [sys.executable, str(PROJECT / "scripts" / "draft.py"), subcommand],
        capture_output=True, text=True, env=env, cwd=str(PROJECT)
    )


def test_export_writes_queue_and_status(tmp_path):
    db = tmp_path / "outreach.db"
    con = _make_db(db)
    con.execute(
        "INSERT INTO leads(business, niche, suburb, hook, offer, status) "
        "VALUES(?, ?, ?, ?, ?, 'qualified')",
        ("Fixfast Plumbing", "plumber", "Bulimba", "24/7 emergency", "AI Receptionist"),
    )
    con.commit()
    con.close()

    result = _run_draft("export", db, tmp_path)
    assert result.returncode == 0, result.stderr

    # Queue JSON must exist in data/ inside PROJECT (draft.py writes there)
    queue_file = PROJECT / "data" / "draft_queue.json"
    assert queue_file.exists(), "draft_queue.json not written"

    queue = json.loads(queue_file.read_text())
    assert len(queue) == 1
    entry = queue[0]
    assert entry["business"] == "Fixfast Plumbing"
    assert "prompt" in entry
    assert "Fixfast Plumbing" in entry["prompt"]

    # Lead status must now be awaiting_draft
    con2 = sqlite3.connect(db)
    row = con2.execute("SELECT status FROM leads WHERE business='Fixfast Plumbing'").fetchone()
    con2.close()
    assert row[0] == "awaiting_draft", f"unexpected status: {row[0]}"


def test_import_creates_draft_and_sets_drafted(tmp_path):
    db = tmp_path / "outreach.db"
    con = _make_db(db)
    con.execute(
        "INSERT INTO leads(business, niche, suburb, hook, offer, status) "
        "VALUES(?, ?, ?, ?, ?, 'awaiting_draft')",
        ("Fixfast Plumbing", "plumber", "Bulimba", "24/7 emergency", "AI Receptionist"),
    )
    con.commit()
    lead_id = con.execute("SELECT id FROM leads WHERE business='Fixfast Plumbing'").fetchone()[0]
    con.close()

    # Simulate the operator-written draft_drafts.json
    drafts_file = PROJECT / "data" / "draft_drafts.json"
    drafts_file.parent.mkdir(parents=True, exist_ok=True)
    drafts_file.write_text(json.dumps([
        {
            "lead_id": lead_id,
            "subject": "quick one about your after-hours calls",
            "body": "Hi Fixfast,\n\nMissed after-hours calls cost you jobs. {{booking_link}}\n",
        }
    ]))

    result = _run_draft("import", db, tmp_path)
    assert result.returncode == 0, result.stderr

    con2 = sqlite3.connect(db)
    con2.row_factory = sqlite3.Row

    # Draft row must exist with pending_approval
    draft_row = con2.execute(
        "SELECT * FROM drafts WHERE lead_id=?", (lead_id,)
    ).fetchone()
    assert draft_row is not None, "no draft row created"
    assert draft_row["status"] == "pending_approval"

    # finalize() must have injected booking_link, unsubscribe, sender_name
    body = draft_row["body"]
    assert "https://jonex.site/#book" in body, "booking_link not injected"
    assert "stop" in body.lower(), "unsubscribe line missing"
    assert "James" in body, "sender_name not appended"

    # Lead must now be 'drafted'
    lead_row = con2.execute("SELECT status FROM leads WHERE id=?", (lead_id,)).fetchone()
    assert lead_row["status"] == "drafted", f"unexpected lead status: {lead_row['status']}"
    con2.close()


def test_import_warns_on_missing_drafts(tmp_path):
    """A lead in awaiting_draft with no matching entry in draft_drafts.json stays put + warns."""
    db = tmp_path / "outreach.db"
    con = _make_db(db)
    # Two leads awaiting_draft, only one draft written
    con.execute(
        "INSERT INTO leads(business, niche, suburb, hook, offer, status) "
        "VALUES(?, ?, ?, ?, ?, 'awaiting_draft')",
        ("Fixfast Plumbing", "plumber", "Bulimba", "24/7", "AI Receptionist"),
    )
    con.execute(
        "INSERT INTO leads(business, niche, suburb, hook, offer, status) "
        "VALUES(?, ?, ?, ?, ?, 'awaiting_draft')",
        ("Rapid Pipes", "plumber", "Newstead", "emergency", "AI Receptionist"),
    )
    con.commit()
    lead_id = con.execute("SELECT id FROM leads WHERE business='Fixfast Plumbing'").fetchone()[0]
    con.close()

    drafts_file = PROJECT / "data" / "draft_drafts.json"
    drafts_file.parent.mkdir(parents=True, exist_ok=True)
    drafts_file.write_text(json.dumps([
        {
            "lead_id": lead_id,
            "subject": "test subject",
            "body": "test body {{booking_link}}",
        }
    ]))

    result = _run_draft("import", db, tmp_path)
    assert result.returncode == 0, result.stderr
    assert "1 drafts created" in result.stdout
    assert "1 still awaiting" in result.stdout


def test_export_empty_when_no_qualified(tmp_path):
    db = tmp_path / "outreach.db"
    _make_db(db).close()

    result = _run_draft("export", db, tmp_path)
    assert result.returncode == 0
    assert "0 leads" in result.stdout

    queue = json.loads((PROJECT / "data" / "draft_queue.json").read_text())
    assert queue == []


def test_no_subcommand_exits_2(tmp_path):
    db = tmp_path / "outreach.db"
    env = os.environ.copy()
    env["OUTREACH_DB"] = str(db)
    result = subprocess.run(
        [sys.executable, str(PROJECT / "scripts" / "draft.py")],
        capture_output=True, text=True, env=env, cwd=str(PROJECT)
    )
    assert result.returncode == 2
