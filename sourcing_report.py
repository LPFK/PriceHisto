"""
Weekly content idea sourcing report for Riftbound.

Reads the local SQLite history built by fetch_tcgcsv.py and outputs:
  - A CSV with all raw numbers (one row per card/signal)
  - A Markdown report phrased as a video script outline

Spike detection — z-score method:
  Baseline = mean + stdev of marketPrice over the past BASELINE_WEEKS weeks
             (the period *before* the lookback window)
  Signal   = average marketPrice during the lookback window
  Z-score  = (signal - baseline_mean) / baseline_stdev
  High z-score → price moved unusually far from its own recent norm.

  LIMITATION: TCGCSV doesn't expose sales volume. "Demand spikes" are
  therefore a price-based proxy only, not a true volume signal.

EU/US gap columns are Phase 2 placeholders — always null in Phase 1.

Usage:
    python sourcing_report.py [lookback_days]
"""
import csv
import statistics
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import config
import db


# ── helpers ───────────────────────────────────────────────────────────────────


def _cutoff(*, days: int = 0, weeks: int = 0) -> str:
    delta = timedelta(days=days, weeks=weeks)
    return (datetime.now(timezone.utc) - delta).strftime("%Y-%m-%d")


# ── computations ──────────────────────────────────────────────────────────────


def compute_movers(conn, lookback_days: int) -> list[dict]:
    """
    Biggest % price changes over the lookback window.
    Compares the earliest available snapshot in the window to the most recent.
    """
    cutoff = _cutoff(days=lookback_days)

    rows = conn.execute(
        """
        SELECT
            a.product_id,
            a.product_name,
            a.sub_type_name,
            a.market_price AS price_then,
            a.date         AS date_then,
            b.market_price AS price_now,
            b.date         AS date_now
        FROM daily_snapshots a
        JOIN daily_snapshots b
          ON a.product_id    = b.product_id
         AND a.sub_type_name = b.sub_type_name
        WHERE a.date = (
            SELECT MIN(s.date) FROM daily_snapshots s
             WHERE s.product_id    = a.product_id
               AND s.sub_type_name = a.sub_type_name
               AND s.date          >= :cutoff
               AND s.market_price  IS NOT NULL
        )
          AND b.date = (
            SELECT MAX(s.date) FROM daily_snapshots s
             WHERE s.product_id    = b.product_id
               AND s.sub_type_name = b.sub_type_name
               AND s.market_price  IS NOT NULL
        )
          AND a.market_price IS NOT NULL
          AND b.market_price IS NOT NULL
          AND a.market_price > 0
          AND a.date < b.date
        """,
        {"cutoff": cutoff},
    ).fetchall()

    movers = []
    for row in rows:
        pct = (row["price_now"] - row["price_then"]) / row["price_then"] * 100
        movers.append(
            {
                "product_id": row["product_id"],
                "product_name": row["product_name"],
                "sub_type_name": row["sub_type_name"],
                "price_before": round(row["price_then"], 2),
                "price_after": round(row["price_now"], 2),
                "pct_change": round(pct, 2),
                "date_from": row["date_then"],
                "date_to": row["date_now"],
            }
        )

    return sorted(movers, key=lambda x: x["pct_change"], reverse=True)


def compute_spikes(conn, lookback_days: int, baseline_weeks: int) -> list[dict]:
    """Z-score of recent avg price vs. N-week rolling baseline."""
    baseline_start = _cutoff(weeks=baseline_weeks)
    window_start = _cutoff(days=lookback_days)

    baseline_rows = conn.execute(
        """
        SELECT product_id, sub_type_name, product_name, market_price
          FROM daily_snapshots
         WHERE date >= :start AND date < :end AND market_price IS NOT NULL
        """,
        {"start": baseline_start, "end": window_start},
    ).fetchall()

    recent_rows = conn.execute(
        """
        SELECT product_id, sub_type_name, market_price
          FROM daily_snapshots
         WHERE date >= :start AND market_price IS NOT NULL
        """,
        {"start": window_start},
    ).fetchall()

    baseline: dict[tuple, list[float]] = defaultdict(list)
    names: dict[tuple, str] = {}
    for r in baseline_rows:
        key = (r["product_id"], r["sub_type_name"])
        baseline[key].append(r["market_price"])
        names[key] = r["product_name"]

    recent: dict[tuple, list[float]] = defaultdict(list)
    for r in recent_rows:
        recent[(r["product_id"], r["sub_type_name"])].append(r["market_price"])

    spikes = []
    for key, prices in baseline.items():
        if len(prices) < 3:
            continue
        mean = statistics.mean(prices)
        stdev = statistics.stdev(prices)
        if stdev < 0.01 or mean < 0.01:
            continue

        recent_prices = recent.get(key)
        if not recent_prices:
            continue

        recent_avg = statistics.mean(recent_prices)
        z = (recent_avg - mean) / stdev

        spikes.append(
            {
                "product_id": key[0],
                "product_name": names[key],
                "sub_type_name": key[1],
                "baseline_mean": round(mean, 2),
                "recent_avg_price": round(recent_avg, 2),
                "z_score": round(z, 2),
            }
        )

    return sorted(spikes, key=lambda x: x["z_score"], reverse=True)


# ── output writers ────────────────────────────────────────────────────────────


_FIELDNAMES = [
    "category",
    "product_id",
    "product_name",
    "sub_type_name",
    "price_before",
    "price_after",
    "pct_change",
    "date_from",
    "date_to",
    "z_score",
    "baseline_mean",
    "eu_price",   # Phase 2 placeholder — always empty in Phase 1
    "gap_pct",    # Phase 2 placeholder — always empty in Phase 1
]


def write_csv(movers: list[dict], spikes: list[dict], path: Path) -> None:
    rows = []

    for m in movers:
        rows.append(
            {
                "category": "price_mover",
                "product_id": m["product_id"],
                "product_name": m["product_name"],
                "sub_type_name": m["sub_type_name"],
                "price_before": m["price_before"],
                "price_after": m["price_after"],
                "pct_change": m["pct_change"],
                "date_from": m["date_from"],
                "date_to": m["date_to"],
                "z_score": "",
                "baseline_mean": "",
                "eu_price": "",
                "gap_pct": "",
            }
        )

    for s in spikes:
        bm = s["baseline_mean"]
        pct = round((s["recent_avg_price"] - bm) / bm * 100, 2) if bm else ""
        rows.append(
            {
                "category": "spike",
                "product_id": s["product_id"],
                "product_name": s["product_name"],
                "sub_type_name": s["sub_type_name"],
                "price_before": s["baseline_mean"],
                "price_after": s["recent_avg_price"],
                "pct_change": pct,
                "date_from": "",
                "date_to": "",
                "z_score": s["z_score"],
                "baseline_mean": s["baseline_mean"],
                "eu_price": "",
                "gap_pct": "",
            }
        )

    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=_FIELDNAMES)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(
    movers: list[dict], spikes: list[dict], path: Path, lookback_days: int
) -> None:
    top = config.TOP_N
    date_str = datetime.now().strftime("%Y-%m-%d")

    gainers = [m for m in movers if m["pct_change"] > 0][:top]
    losers = sorted(
        [m for m in movers if m["pct_change"] < 0], key=lambda x: x["pct_change"]
    )[:top]
    top_spikes = [s for s in spikes if s["z_score"] > 0][:top]

    no_data = "_Pas assez de données._"

    def mover_line(m: dict) -> str:
        sign = "+" if m["pct_change"] > 0 else ""
        return (
            f"- **{m['product_name']}** ({m['sub_type_name']}) : "
            f"{sign}{m['pct_change']}% en {lookback_days} jours "
            f"({m['price_before']}$ → {m['price_after']}$)"
        )

    def spike_line(s: dict) -> str:
        return (
            f"- **{s['product_name']}** ({s['sub_type_name']}) : "
            f"z-score {s['z_score']} "
            f"(moy. baseline {s['baseline_mean']}$ → récent {s['recent_avg_price']}$)"
        )

    sections = [
        f"# Riftbound — Rapport de sourcing ({date_str})",
        f"_Fenêtre d'analyse : {lookback_days} jours · Source : TCGPlayer via TCGCSV_",
        (
            "_Note : Les pics sont calculés sur les prix uniquement — "
            "TCGCSV n'expose pas les volumes de ventes._"
        ),
        "",
        "---",
        "",
        "## Hausses de prix",
        "",
        *([mover_line(m) for m in gainers] if gainers else [no_data]),
        "",
        "## Baisses de prix",
        "",
        *([mover_line(m) for m in losers] if losers else [no_data]),
        "",
        "## Pics inhabituels (proxy demande)",
        "",
        *([spike_line(s) for s in top_spikes] if top_spikes else [_no_baseline_data()]),
        "",
        "---",
        "",
        "## Écart EU/US",
        "",
        "_Phase 2 — données Cardmarket non encore intégrées._",
    ]

    path.write_text("\n".join(sections), encoding="utf-8")


def _no_baseline_data() -> str:
    return "_Pas assez de données de baseline (minimum 3 jours avant la fenêtre d'analyse)._"


# ── entry point ───────────────────────────────────────────────────────────────


def run(lookback_days: int = config.LOOKBACK_DAYS) -> None:
    conn = db.get_connection()

    movers = compute_movers(conn, lookback_days)
    spikes = compute_spikes(conn, lookback_days, config.BASELINE_WEEKS)

    output_dir = Path(config.OUTPUT_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d")
    csv_path = output_dir / f"sourcing_{stamp}.csv"
    md_path = output_dir / f"sourcing_{stamp}.md"

    write_csv(movers, spikes, csv_path)
    write_markdown(movers, spikes, md_path, lookback_days)

    gainers = [m for m in movers if m["pct_change"] > 0]
    losers = [m for m in movers if m["pct_change"] < 0]
    sig_spikes = [s for s in spikes if s["z_score"] > 2]

    print(f"CSV     -> {csv_path}")
    print(f"Rapport -> {md_path}")
    print(
        f"  Hausses : {len(gainers)}"
        f" | Baisses : {len(losers)}"
        f" | Pics (z > 2) : {len(sig_spikes)}"
    )


if __name__ == "__main__":
    days = int(sys.argv[1]) if len(sys.argv) > 1 else config.LOOKBACK_DAYS
    run(days)
