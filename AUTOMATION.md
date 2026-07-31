# Riftbound — Daily Automation & Data Pipeline

## How data collection works

TCGCSV publishes a fresh snapshot of all TCGPlayer prices once per day, around **20:00 UTC** (~22:00 Paris / ~16:00 EST). It has no historical endpoint — it only ever returns today's prices. This tool works around that by saving each day's snapshot locally into SQLite, building its own history over time.

The two scripts that must run each day:

| Script | What it does |
|---|---|
| `fetch_tcgcsv.py` | Checks `last-updated.txt`, pulls today's Riftbound prices if new, stores them in `data/riftbound.db` |
| `sourcing_report.py` | Reads the local history, computes movers + spikes, writes `reports/sourcing_YYYYMMDD.csv` and `.md` |

Running `fetch_daily.bat` executes both in order and logs the result to `logs/fetch.log`.

---

## Storage capacity

The current schema stores ~1,843 rows per day (one per card/variant). At that rate:

| Period | Rows | Estimated size |
|---|---|---|
| 1 month | ~55k | ~11 MB |
| 6 months | ~330k | ~66 MB |
| 1 year | ~670k | ~130 MB |

SQLite handles tens of millions of rows without issue. **No schema changes are needed** — you can accumulate months or years of data as-is.

---

## Windows Task Scheduler setup

### Step 1 — Open Task Scheduler
Press `Win + S`, search for **Task Scheduler**, open it.

### Step 2 — Create a new task
In the right panel, click **Create Task** (not "Create Basic Task" — the full version gives more control).

### Step 3 — General tab
- **Name:** `Riftbound Daily Fetch`
- **Description:** Fetches TCGPlayer prices via TCGCSV and generates the weekly sourcing report.
- Check **Run whether user is logged on or not**
- Check **Run with highest privileges** (avoids permission issues with file writes)

### Step 4 — Triggers tab
Click **New...**

- **Begin the task:** On a schedule
- **Settings:** Daily
- **Start:** Set to `21:00:00` (gives TCGCSV ~1 hour after its 20:00 UTC build to finish)
- **Recur every:** 1 day
- Click OK

### Step 5 — Actions tab
Click **New...**

- **Action:** Start a program
- **Program/script:** `C:\PriceHisto\fetch_daily.bat`
- **Start in:** `C:\PriceHisto`
- Click OK

### Step 6 — Conditions tab
- Uncheck **Start the task only if the computer is on AC power** if you're on a laptop and want it to run on battery too
- Optionally check **Wake the computer to run this task** if your machine sleeps at night

### Step 7 — Settings tab
- Check **Run task as soon as possible after a scheduled start is missed** — this catches up if the machine was off at 21:00

### Step 8 — Save
Click OK. Enter your Windows password when prompted (required for "run whether logged on or not").

### Verify it works
Right-click the task → **Run** to trigger it immediately. Then check `logs/fetch.log` — you should see a timestamped entry with `[done]` at the bottom.

---

## Checking the log

```
logs\fetch.log
```

Each run appends a block like:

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

If you see `[fetch] FAILED` or `[report] FAILED`, the corresponding script errored — the full traceback will be on the lines above.

---

## How long until you see real signals?

| Days of history | What you get |
|---|---|
| 1 day | Nothing — no baseline to compare against |
| 2 days | First price movers appear (% change day-over-day) |
| 4–5 days | Spike detection starts working (needs ≥3 baseline days before the lookback window) |
| 2+ weeks | Reliable signals — enough history to distinguish real moves from noise |

The lookback window and baseline length are configurable in `config.py` (`LOOKBACK_DAYS`, `BASELINE_WEEKS`).

---

## Future improvements

### Short term (easy wins)

**Email or notification on run completion**
Add a `curl` call or Python `smtplib` block at the end of `fetch_daily.bat` (or a wrapper script) to send yourself a summary when the daily job finishes — especially useful for catching `FAILED` runs.

**Log rotation**
`fetch.log` grows forever. Add a simple rotation: keep the last 30 days of log entries, trim older ones. Python's `logging.handlers.RotatingFileHandler` handles this cleanly if you move logging into the scripts themselves.

**Dashboard auto-refresh**
The Streamlit dashboard currently loads the latest CSV at startup. Add `st.rerun()` on a timer (e.g. `time.sleep(3600); st.rerun()`) so it picks up the new report automatically each day without a manual refresh.

### Medium term

**Cardmarket EU prices (Phase 2)**
The `eu_price` and `gap_pct` columns are already in the schema and CSV — they're just null. Plugging in a Cardmarket data source (via their official API if you qualify, or a third-party mirror) would unlock the EU/US arbitrage signal, which is the original goal of this project.

**Volume proxy via eBay sold listings**
TCGCSV doesn't expose sales volume. eBay's `Finding API` (free tier) returns sold listing counts for a search query — not perfect, but a real demand signal to complement the price-only z-score.

**Price chart per card**
Add a Plotly sparkline in the dashboard that shows the full price history for any selected card. One `st.line_chart` call on the SQLite data is enough.

**Automated video script draft**
The Markdown report is already written to be "dropped almost directly into a script." A small Claude API call (or a simple template) at the end of `sourcing_report.py` could turn the top 3 movers into a ready-to-record bullet script and save it alongside the report.

**Multi-game support**
TCGCSV covers all TCGPlayer games (Pokémon, MTG, One Piece, etc.). The fetcher's `categoryId` is already pulled dynamically from the API — supporting additional games is just a config change and a filter in the dashboard.

### Long term

**Web deployment**
The dashboard is local-only by design. If you ever want to share it (team, community), Streamlit Community Cloud deploys directly from a GitHub repo with zero infrastructure. The main addition needed: swap SQLite for a hosted Postgres (e.g. Supabase free tier).

**Alerting on breakout cards**
Rather than reviewing the dashboard manually, add a threshold check in `sourcing_report.py`: if any card has `pct_change > 50%` or `z_score > 3`, immediately send a push notification (Pushover, Telegram bot, or Discord webhook are all one API call).
