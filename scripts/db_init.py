import sqlite3, pathlib, sys

DB = pathlib.Path(__file__).resolve().parents[1] / "data" / "outreach.db"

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
  remark TEXT DEFAULT '',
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
CREATE TABLE IF NOT EXISTS sends (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lead_id INTEGER NOT NULL REFERENCES leads(id),
  draft_id INTEGER REFERENCES drafts(id),
  kind TEXT NOT NULL DEFAULT 'initial',
  sent_at TEXT DEFAULT (datetime('now')),
  dry_run INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS suppression (
  email TEXT,
  domain TEXT,
  reason TEXT,
  created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS replies (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  lead_id INTEGER REFERENCES leads(id),
  detected_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS coverage (
  location TEXT PRIMARY KEY,
  last_harvested_at TEXT,
  leads_found INTEGER NOT NULL DEFAULT 0
);
"""

def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(SCHEMA)
    con.commit()
    con.close()
    print(f"schema ready at {DB}")

if __name__ == "__main__":
    sys.exit(main())
