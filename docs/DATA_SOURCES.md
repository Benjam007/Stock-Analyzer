# Data sources

Research and education only. Not financial advice.

## Sources and independence
- **Kobo Terminal** and **Mansa API** are sister products and returned
  identical watchlist prices and volumes in live tests on 31 Dec 2026.
  They count as **one pipeline**, not two independent confirmations.
- **NGN Market** is the independent check.
- **NGX filings/disclosures** are the source of truth for financial
  statements, dividends, offers, rights issues, share count changes
  and director dealings. Vendor ratios are hints only.

## Consensus rules
- Price: accept when Kobo/Mansa and NGN Market agree within 0.5% for
  the same trade date; use the median. Otherwise label **Conflict**
  and recheck at the completed close. Intraday spreads often resolve.
- Volume/value: accept within 2%; liquidity gates use the lower figure.
  Intraday volume disagreed materially in testing; prefer closing data.
- Shares outstanding / market cap: agreement within 1% or verify in a
  filing. Market cap must equal price x shares within rounding.
- Dividends: amount, qualification and payment dates must match or be
  verified from the NGX disclosure.
- Corporate actions (rights, public offer, bonus, split, suspension,
  share-count jump) freeze automated scoring until checked. Adjusted
  price/market-cap history is required; raw percentage tables mislead.

## Confidence labels
High (independent agreement plus filing), Medium (two pipelines agree),
Low (one source or stale), Conflict (material disagreement; do not score).

## Storage and licences
Keep every raw vendor response with vendor, endpoint, retrieval time,
trade date and licence tier. Consensus values are derived, never a
replacement for raw evidence. No API keys in this repo; keys live in
secure storage outside version control. Check each vendor licence
before any public display (GitHub Pages dashboard) or commercial use;
free tiers are for personal research.

## Next step: replace Yahoo/Investing for NGX

Yahoo `*.LG` tickers and Investing.com scraping are unreliable from GitHub
runners (403s, missing/delisted errors, layout changes). They remain only as
legacy fallback for US tickers and old prototype paths.

Planned NGX data layer (`src/research/data_sources.py`):

1. Fetch watchlist snapshots from Kobo Terminal (Mansa = same pipeline) and
   NGN Market using keys from environment/secrets only.
2. Store raw responses with vendor, endpoint, retrieval time, trade date and
   licence tier outside public commits unless licence allows display.
3. Apply consensus rules above; label Conflict instead of scoring.
4. Verify material fields (shares, dividends, director dealings, offers)
   against NGX filings before any Research deeper / Entry zone label.
5. Feed consensus rows into the research sheet and dashboard JSON; keep
   personal holdings and raw vendor data out of the public Pages build
   unless licence and privacy checks pass.

No live vendor calls are wired into CI yet. Wiring requires the three NGX
secrets above, a licence check for public display, and a verified run.
