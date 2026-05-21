import sqlite3
import os

DB_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(DB_DIR, "leads.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    if os.path.exists(DB_PATH):
        return False

    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE leads (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            place_id          TEXT UNIQUE,
            business_name     TEXT NOT NULL,
            category          TEXT,
            address           TEXT,
            city              TEXT,
            country           TEXT,
            phone             TEXT,
            website           TEXT,
            rating            REAL,
            review_count      INTEGER,
            email             TEXT,
            email_source      TEXT,
            instagram_handle  TEXT,
            instagram_url     TEXT,
            email_message     TEXT,
            dm_message        TEXT,
            status            TEXT DEFAULT 'Discovered',
            contacted_at      TEXT,
            notes             TEXT,
            created_at        TEXT DEFAULT (datetime('now')),
            updated_at        TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE search_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            city        TEXT,
            niche       TEXT,
            result_count INTEGER,
            searched_at TEXT DEFAULT (datetime('now'))
        );

        CREATE INDEX idx_leads_status ON leads(status);
        CREATE INDEX idx_leads_place_id ON leads(place_id);
        CREATE INDEX idx_leads_city ON leads(city);
        CREATE INDEX idx_search_log_city_niche ON search_log(city, niche);
    """)

    conn.commit()
    conn.close()
    return True
