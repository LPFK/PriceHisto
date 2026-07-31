import sqlite3
from pathlib import Path

import config


def get_connection() -> sqlite3.Connection:
    db_path = Path(config.DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS daily_snapshots (
            date           TEXT    NOT NULL,
            product_id     INTEGER NOT NULL,
            product_name   TEXT    NOT NULL,
            group_id       INTEGER NOT NULL,
            group_name     TEXT,
            sub_type_name  TEXT    NOT NULL,
            market_price   REAL,
            low_price      REAL,
            PRIMARY KEY (date, product_id, sub_type_name)
        );

        CREATE TABLE IF NOT EXISTS sync_log (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            synced_at         TEXT NOT NULL,
            tcgcsv_timestamp  TEXT NOT NULL
        );

        -- Persists user's "used" / "skip" marks from the dashboard
        CREATE TABLE IF NOT EXISTS card_status (
            product_id     INTEGER NOT NULL,
            sub_type_name  TEXT    NOT NULL,
            status         TEXT    NOT NULL CHECK(status IN ('used', 'skip')),
            updated_at     TEXT    NOT NULL,
            PRIMARY KEY (product_id, sub_type_name)
        );
    """)
    conn.commit()
