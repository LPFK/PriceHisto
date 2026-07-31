# Riftbound TCG content automation — project context

## Overview
This extends the existing Riftbound arbitrage scanner project to support a TikTok content strategy. Goal: automate the weekly "what should I make a video about" step (~30-45 min/week saved).

## Existing components (already built)
- Python arbitrage scanner: finds buy/sell arbitrage opportunities on Riftbound cards
  - Buy-side: EU marketplaces, primarily Cardmarket
  - Sell-side: US platforms, primarily TCGPlayer (also eBay US)
  - Data acquisition options evaluated: Bright Data, Scrappey, tcgapi.dev

## Phase 1 (this task): US side only, via TCGCSV

Direct scraping of TCGPlayer and Cardmarket is against both sites' Terms of Service, and Cardmarket in particular has real anti-bot protection. For this phase, use TCGCSV (https://tcgcsv.com) as the data source instead — it's a free, public, explicitly-sanctioned mirror of TCGPlayer's catalog and pricing data, updated daily. No scraping involved.

**TCGCSV structure (4-tier hierarchy):**
- `GET https://tcgcsv.com/tcgplayer/categories` → list of games, each with a `categoryId` (find Riftbound's here)
- `GET https://tcgcsv.com/tcgplayer/{categoryId}/groups` → sets within that game, each with a `groupId`
- `GET https://tcgcsv.com/tcgplayer/{categoryId}/{groupId}/products` → cards/products in that set (`productId`, name, extendedData with rarity/number/etc.)
- `GET https://tcgcsv.com/tcgplayer/{categoryId}/{groupId}/prices` → prices per `productId` + `subTypeName` (lowPrice, midPrice, highPrice, marketPrice, directLowPrice)
- CSV equivalents are available for each endpoint too
- `GET https://tcgcsv.com/last-updated.txt` → single timestamp of the most recent daily build

**Mandatory usage rules (from TCGCSV's own docs), must be respected by any script hitting it:**
- Data refreshes once per day, around 20:00 UTC — never poll more often than once per day
- Check `last-updated.txt` first; only pull the full data if the timestamp is newer than the last successful local sync
- Set a custom, descriptive `User-Agent` header (e.g. `RiftboundSourcing/1.0`) — generic/missing ones may get blocked
- Add a ~100ms sleep between requests in any loop
- Stay under 10,000 requests per 24h (not a concern at this game's scale)
- CORS is restrictive by design — this is meant to be pulled server-side/by a script, not from a browser

## Phase 2 (later, not in scope now): Cardmarket / EU side
Cardmarket has no equivalent free mirror and has meaningfully more bot protection than TCGPlayer. The EU side of the sourcing report (and the EU/US gap signal) will be added in a later pass. Don't build Cardmarket scraping/fetching as part of this task — leave a clear extension point (e.g. an EU price column that's currently empty/null) so it can be plugged in later without reworking the report format.

## New feature: weekly idea sourcing report
For Phase 1, based only on TCGPlayer/US data pulled via TCGCSV:

1. Largest price variations (up and down) over the past week (window should be configurable), computed from locally-stored daily price snapshots (TCGCSV itself has no history — the script needs to build its own by saving each day's pull)
2. Demand spikes: cards with a sudden change relative to their own baseline (price-based for now, since TCGCSV doesn't expose sales volume — note this limitation clearly rather than inventing a volume proxy)
3. EU/US price gap column: left as a placeholder/null until Phase 2 adds Cardmarket data

Output needed:
- A CSV with the raw numbers (card, price before/after, % change, timeframe, EU price placeholder, gap % placeholder)
- A short human-readable Markdown report ranking the top items per category, written so it can be dropped almost directly into a video script (e.g. "Card X is up 42% in 5 days, here's why")

## Personal interface
A small personal dashboard to review this weekly output — not public-facing, just for personal use. Should show:
- A sortable/filterable table of top movers and spikes (EU/US gap column present but empty until Phase 2)
- Simple filters (date range, category)
- A way to mark an item as "used for a video" / "not interesting", persisted locally

## Constraints
- Code and technical docs: English
- UI-facing text in the personal dashboard: French
- Keep dependencies minimal — this is a personal/local tool, not meant to be deployed
- Reuse the scanner's existing code structure where relevant, but the TCGCSV fetching logic will be new (the old scanner didn't use TCGCSV)
- Respect TCGCSV's usage rules above exactly as written — this is the one external dependency in this phase and it must stay a good citizen

## Suggested stack
- Python (same as existing scanner)
- Local storage for daily price snapshots (SQLite recommended — needed to compute week-over-week variations since TCGCSV has no history endpoint)
- Streamlit for the dashboard (fastest path to something usable locally) — open to an alternative if it fits the existing scanner's structure better
- SQLite or a plain JSON file for persisting "used/skip" marks (can reuse the same SQLite db as the price snapshots)
