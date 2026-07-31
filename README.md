# PriceHisto — Riftbound TCG Price Tracker

A personal tool that tracks daily **Riftbound TCG** card prices from TCGPlayer (via [TCGCSV](https://tcgcsv.com)), builds a local price history in SQLite, and generates weekly sourcing reports to identify which cards are spiking, crashing, or worth making a video about.

## What it does

- **Fetches** daily price snapshots for all Riftbound cards from TCGCSV (a free, official TCGPlayer mirror)
- **Stores** each day's prices in a local SQLite database to build historical data over time — TCGCSV has no history endpoint, so the tool builds its own
- **Generates** a weekly sourcing report: top price movers (up and down), demand spikes (z-score based), and placeholders for the EU/US arbitrage gap (Phase 2)
- **Displays** everything in a local Streamlit dashboard with sortable tables, date filters, and the ability to mark cards as used or skipped

## Project structure

```
PriceHisto/
├── fetch_tcgcsv.py      # Fetches today's prices from TCGCSV if new data is available
├── sourcing_report.py   # Computes movers + spikes, writes CSV + Markdown reports
├── dashboard.py         # Streamlit dashboard for reviewing reports
├── db.py                # SQLite schema and helper functions
├── config.py            # All tunable parameters (lookback window, thresholds, paths)
├── fetch_daily.bat      # Runs both scripts in sequence; schedule this in Task Scheduler
├── data/
│   └── riftbound.db     # Local SQLite database (price history + card metadata)
├── reports/             # Generated reports: sourcing_YYYYMMDD.csv + .md
└── .streamlit/
    └── config.toml      # Dashboard theme
```

## Setup

**Requirements:** Python 3.10+, Windows (for the `.bat` automation — the scripts themselves are cross-platform)

```bash
pip install -r requirements.txt
```

**First run:**

```bash
python fetch_tcgcsv.py   # pulls today's prices
python sourcing_report.py  # generates the report (needs ≥2 days of data for movers)
streamlit run dashboard.py  # opens the dashboard
```

After the first fetch you'll have one day of data. Movers appear after 2 days; spike detection is reliable after 4–5 days; meaningful signals after 2+ weeks.

## Automation (Windows Task Scheduler)

Schedule `fetch_daily.bat` to run at **21:00 daily** — this gives TCGCSV ~1 hour after its 20:00 UTC build to finish. Full setup instructions are in [`AUTOMATION.md`](AUTOMATION.md).

Each run logs to `logs/fetch.log`:

```
=============================
Thu 07/31/2026 21:00:01
=============================
[fetch] Starting...
New TCGCSV build: 2026-07-31T20:21:33+0000. Fetching Riftbound data...
Stored 1843 price records for 2026-07-31.
[report] Starting...
CSV     -> reports\sourcing_20260731.csv
Rapport -> reports\sourcing_20260731.md
  Hausses : 12 | Baisses : 8 | Pics (z > 2) : 3
[done]
```

## Configuration

All tunable parameters live in `config.py`:

| Key | Default | Description |
|---|---|---|
| `LOOKBACK_DAYS` | `7` | Price change window for movers report |
| `BASELINE_WEEKS` | `4` | Weeks of history used for z-score baseline |
| `TOP_N` | `10` | Number of top movers to include in the report |
| `DB_PATH` | `data/riftbound.db` | SQLite database location |
| `OUTPUT_DIR` | `reports` | Where CSV + Markdown reports are written |

## Data source

All price data comes from [TCGCSV](https://tcgcsv.com) — a free, publicly available daily mirror of TCGPlayer pricing, used in accordance with their usage rules:

- Data is fetched at most once per day, after checking `last-updated.txt`
- Custom `User-Agent` header is set (`RiftboundSourcing/1.0`)
- ~100ms sleep between requests in any loop

## Roadmap

- **Phase 2:** Plug in Cardmarket EU prices to unlock the EU/US arbitrage signal (`eu_price` and `gap_pct` columns are already in the schema, currently null)
- Price chart per card (Plotly sparkline in the dashboard)
- Push notification on breakout cards (z-score > 3 or +50% move)
- Automated video script draft from the top movers via Claude API

See [`AUTOMATION.md`](AUTOMATION.md) for the full future improvements list.

---

Dashboard UI is in French. Code and docs are in English.
