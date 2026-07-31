Read CONTEXT.md in this repo first for background before doing anything else.

I want to build a weekly "content idea sourcing" feature on top of my existing Riftbound arbitrage scanner project, plus a small personal dashboard to review it.

This is Phase 1: TCGPlayer/US side only, via TCGCSV. Cardmarket/EU is out of scope for now, but leave a clean extension point for it (see CONTEXT.md).

## Task 1 — daily TCGCSV fetch + local history (`fetch_tcgcsv.py`)

- Find Riftbound's `categoryId` from `https://tcgcsv.com/tcgplayer/categories`
- Pull groups, products, and prices for that category from TCGCSV (see CONTEXT.md for the exact endpoints)
- Join products and prices on `productId` (+ `subTypeName`)
- Store a daily snapshot locally in SQLite (card/productId, subTypeName, marketPrice, lowPrice, date) — this is what lets us compute variations later, since TCGCSV itself has no history
- Follow TCGCSV's usage rules exactly: check `last-updated.txt` before pulling, skip if no new build since the last successful sync, set a descriptive User-Agent, ~100ms sleep between requests, never poll more than once a day
- Runnable manually and easy to schedule later (cron) — don't build the scheduler itself

## Task 2 — weekly sourcing report (`sourcing_report.py`)

- Reads the local SQLite history built by `fetch_tcgcsv.py`
- Over a configurable lookback window (default 7 days), compute:
  - Top N price movers, both biggest % increase and biggest % decrease
  - Demand spikes based on price movement relative to a rolling baseline (e.g. z-score or ratio vs. N-week average) — propose a simple, explainable method. Note clearly in the report/docs that this is a price-based proxy, since TCGCSV doesn't expose sales volume.
  - Include an EU price / gap % column in the output, left null/empty for now — this is the Phase 2 extension point, don't implement the EU side
- Output both:
  - A CSV with all the raw numbers
  - A short Markdown report summarizing the top 5-10 items per category in plain language, phrased so it can be used directly as a video script outline (e.g. "Card X is up 42% in 5 days")

## Task 3 — personal dashboard (`dashboard.py`)

- Streamlit app that loads the latest CSV/report from `sourcing_report.py`
- Sortable/filterable table of movers and spikes (EU/gap column shown but empty for now)
- Ability to mark an item as "used" or "skip", persisted locally (can reuse the same SQLite db)
- UI text in French, code and comments in English
- Keep it simple — personal tool, not something to productionize

## Before assuming

If the existing scanner's code structure isn't clear from the repo, ask me rather than guessing. This is a new data path (TCGCSV), not a reuse of the old scanner's scraping logic, so don't force-fit it into the old scraper code if it doesn't make sense.
