# Session resume — Riftbound Sourcing

## What was built (all files complete and written)

| File | Purpose | Status |
|------|---------|--------|
| `config.py` | Constants (URLs, paths, window sizes) | Done |
| `db.py` | SQLite schema + helpers (3 tables) | Done |
| `fetch_tcgcsv.py` | Daily TCGCSV sync → SQLite | Done |
| `sourcing_report.py` | Weekly CSV + Markdown report generation | Done |
| `dashboard.py` | Streamlit dashboard (French UI, functional) | Done — needs intent pass |
| `requirements.txt` | requests, streamlit, pandas | Done |

## What's next

**Immediate:** Run the `intent` plugin on `dashboard.py` to redesign the UI.

Design direction already decided:
- Dark palette (background ~`#0f1117`)
- Accent: purple/violet or teal
- Card-style KPI metrics
- Clean table with subtle row hover
- Refined sidebar filter controls
- Feels like a sleek analytics/trading tool
- UI text stays in French

## Run order (first use)

```
pip install -r requirements.txt
python fetch_tcgcsv.py          # build initial price history
python sourcing_report.py       # generate reports/sourcing_YYYYMMDD.csv + .md
streamlit run dashboard.py      # open dashboard
```

## Architecture notes

- TCGCSV is the only external dependency (free public TCGPlayer mirror, updated daily ~20:00 UTC)
- `fetch_tcgcsv.py` checks `last-updated.txt` before pulling — safe to run multiple times/day
- Spike detection = z-score of recent avg price vs. N-week baseline (price proxy only, no volume data from TCGCSV)
- `eu_price` and `gap_pct` columns exist in CSV + dashboard but are always null — Phase 2 extension point for Cardmarket data
- All status marks (used/skip) persist in the same SQLite DB (`data/riftbound.db`, `card_status` table)
