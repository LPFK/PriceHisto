"""
Daily sync of Riftbound prices from TCGCSV into local SQLite.

Run manually or schedule via cron/Task Scheduler. Safe to run multiple times
per day — it skips the full pull if TCGCSV hasn't published a new build since
the last successful sync.

Usage:
    python fetch_tcgcsv.py
"""
import time
from datetime import datetime, timezone

import requests

import config
import db


def _extract(response_data) -> list:
    """Handle both {'results': [...]} and plain-list TCGCSV responses."""
    if isinstance(response_data, dict):
        return response_data.get("results", [])
    return response_data


def get_remote_timestamp(session: requests.Session) -> str:
    resp = session.get(f"{config.TCGCSV_BASE}/last-updated.txt", timeout=15)
    resp.raise_for_status()
    return resp.text.strip()


def get_last_synced_timestamp(conn) -> str | None:
    row = conn.execute(
        "SELECT tcgcsv_timestamp FROM sync_log ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return row["tcgcsv_timestamp"] if row else None


def find_riftbound_category_id(session: requests.Session) -> int:
    resp = session.get(f"{config.TCGCSV_BASE}/tcgplayer/categories", timeout=15)
    resp.raise_for_status()
    categories = _extract(resp.json())
    for cat in categories:
        if "riftbound" in cat.get("name", "").lower():
            return cat["categoryId"]
    available = [c.get("name") for c in categories]
    raise RuntimeError(
        f"Riftbound not found in TCGCSV categories. Available: {available}"
    )


def fetch_snapshot(session: requests.Session, category_id: int) -> list[dict]:
    """Fetch all products + prices for the category; return joined rows."""
    time.sleep(0.1)
    resp = session.get(
        f"{config.TCGCSV_BASE}/tcgplayer/{category_id}/groups", timeout=15
    )
    resp.raise_for_status()
    groups = _extract(resp.json())

    rows = []
    for group in groups:
        group_id = group["groupId"]
        group_name = group.get("name", "")

        time.sleep(0.1)
        prod_resp = session.get(
            f"{config.TCGCSV_BASE}/tcgplayer/{category_id}/{group_id}/products",
            timeout=15,
        )
        prod_resp.raise_for_status()
        product_map = {p["productId"]: p for p in _extract(prod_resp.json())}

        time.sleep(0.1)
        price_resp = session.get(
            f"{config.TCGCSV_BASE}/tcgplayer/{category_id}/{group_id}/prices",
            timeout=15,
        )
        price_resp.raise_for_status()

        for price in _extract(price_resp.json()):
            pid = price["productId"]
            product = product_map.get(pid, {})
            rows.append(
                {
                    "product_id": pid,
                    "product_name": product.get("name", f"Product {pid}"),
                    "group_id": group_id,
                    "group_name": group_name,
                    "sub_type_name": price.get("subTypeName", "Normal"),
                    "market_price": price.get("marketPrice"),
                    "low_price": price.get("lowPrice"),
                }
            )

    return rows


def store_snapshot(conn, rows: list[dict], date: str) -> int:
    with conn:
        conn.executemany(
            """
            INSERT OR REPLACE INTO daily_snapshots
              (date, product_id, product_name, group_id, group_name,
               sub_type_name, market_price, low_price)
            VALUES (:date, :product_id, :product_name, :group_id, :group_name,
                    :sub_type_name, :market_price, :low_price)
            """,
            [{**row, "date": date} for row in rows],
        )
    return len(rows)


def run() -> None:
    conn = db.get_connection()
    db.init_schema(conn)

    session = requests.Session()
    session.headers["User-Agent"] = config.USER_AGENT

    remote_ts = get_remote_timestamp(session)
    local_ts = get_last_synced_timestamp(conn)

    if remote_ts == local_ts:
        print(f"Already up to date (TCGCSV build: {remote_ts}). Nothing to do.")
        return

    print(f"New TCGCSV build: {remote_ts}. Fetching Riftbound data...")

    category_id = find_riftbound_category_id(session)
    print(f"Riftbound categoryId: {category_id}")

    rows = fetch_snapshot(session, category_id)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    count = store_snapshot(conn, rows, today)

    with conn:
        conn.execute(
            "INSERT INTO sync_log (synced_at, tcgcsv_timestamp) VALUES (?, ?)",
            (datetime.now(timezone.utc).isoformat(), remote_ts),
        )

    print(f"Stored {count} price records for {today}.")


if __name__ == "__main__":
    run()
