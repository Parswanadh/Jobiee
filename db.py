"""SQLite database for Track B (devs, incubators, company mapping)."""

import sqlite3
from datetime import datetime
from pathlib import Path

DB_DIR = Path(__file__).parent / "data"
DB_PATH = DB_DIR / "outreach.db"


def _ensure_db():
    DB_DIR.mkdir(exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


class DB:
    """SQLite database for dev, incubator, and company mapping records."""

    def __init__(self):
        """Open DB connection and ensure tables exist."""
        self.conn = _ensure_db()
        self._init_tables()

    def _init_tables(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS devs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE,
                company TEXT,
                role TEXT,
                expertise_tags TEXT,
                tier INTEGER CHECK(tier IN (1,2,3)),
                source TEXT,
                profile_url TEXT,
                scraped_at TEXT,
                outreach_status TEXT DEFAULT 'pending',
                notes TEXT
            );
            CREATE TABLE IF NOT EXISTS incubators (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE,
                type TEXT,
                eligibility TEXT,
                application_url TEXT,
                benefits TEXT,
                deadline TEXT,
                source TEXT,
                scraped_at TEXT
            );
            CREATE TABLE IF NOT EXISTS dev_company_map (
                dev_id INTEGER REFERENCES devs(id),
                company_name TEXT,
                UNIQUE(dev_id, company_name)
            );
        """)
        # Migration: add social link columns if missing
        for col in ["social_blog", "social_twitter"]:
            try:
                self.conn.execute(f"ALTER TABLE devs ADD COLUMN {col} TEXT DEFAULT ''")
            except Exception:
                pass
        self.conn.commit()

    def upsert_dev(self, dev: dict) -> int:
        """Insert or update a developer record. Returns dev id."""
        now = datetime.now().isoformat()
        cur = self.conn.execute("""
            INSERT INTO devs(full_name, email, company, role, expertise_tags,
                             tier, source, profile_url, scraped_at,
                             social_blog, social_twitter)
            VALUES(?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(email) DO UPDATE SET
                company=excluded.company,
                role=excluded.role,
                expertise_tags=excluded.expertise_tags,
                tier=excluded.tier,
                scraped_at=excluded.scraped_at,
                social_blog=excluded.social_blog,
                social_twitter=excluded.social_twitter
        """, (
            dev["full_name"], dev.get("email", ""), dev.get("company", ""),
            dev.get("role", ""), dev.get("expertise_tags", ""),
            dev.get("tier"), dev.get("source", ""),
            dev.get("profile_url", ""), now,
            dev.get("social_blog", ""), dev.get("social_twitter", ""),
        ))
        self.conn.commit()
        return cur.lastrowid

    def upsert_incubator(self, inc: dict) -> int:
        """Insert or update an incubator record. Returns incubator id."""
        now = datetime.now().isoformat()
        cur = self.conn.execute("""
            INSERT INTO incubators(name, type, eligibility, application_url,
                                   benefits, deadline, source, scraped_at)
            VALUES(?,?,?,?,?,?,?,?)
            ON CONFLICT(name) DO UPDATE SET
                type=excluded.type, eligibility=excluded.eligibility,
                benefits=excluded.benefits, deadline=excluded.deadline,
                scraped_at=excluded.scraped_at
        """, (
            inc["name"], inc.get("type", ""), inc.get("eligibility", ""),
            inc.get("application_url", ""), inc.get("benefits", ""),
            inc.get("deadline", ""), inc.get("source", ""), now,
        ))
        self.conn.commit()
        return cur.lastrowid

    def link_dev_to_company(self, dev_id: int, company_name: str):
        """Link a developer to a company in the mapping table."""
        self.conn.execute("""
            INSERT OR IGNORE INTO dev_company_map(dev_id, company_name)
            VALUES(?,?)
        """, (dev_id, company_name))
        self.conn.commit()

    def get_pending_devs(self, tier: int = None, limit: int = 50) -> list[dict]:
        """Fetch devs with pending outreach status, optionally filtered by tier."""
        sql = "SELECT * FROM devs WHERE outreach_status='pending'"
        params = []
        if tier:
            sql += " AND tier=?"
            params.append(tier)
        sql += " ORDER BY scraped_at DESC LIMIT ?"
        params.append(limit)
        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def update_outreach_status(self, dev_id: int, status: str, notes: str = ""):
        """Update outreach status and notes for a developer."""
        self.conn.execute(
            "UPDATE devs SET outreach_status=?, notes=? WHERE id=?",
            (status, notes, dev_id),
        )
        self.conn.commit()

    def close(self):
        """Close the database connection."""
        self.conn.close()
