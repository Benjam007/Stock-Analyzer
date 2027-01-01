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

## Wired in (2027-01-01)

`src/research/data_sources.py` now implements the layer above and
`src/run_pipeline.py` uses it for every NGX name; Yahoo/Investing
downloading runs for US tickers only. One call per vendor per run
(free-tier friendly): Kobo first, Mansa only as same-pipeline fallback,
NGN Market as independent check. Ticker aliases: WAPCO -> HBMNG,
FBNH -> FIRSTHOLDCO. Consensus rows (price, conservative volume/value,
market cap, shares, sector, confidence, source prices) feed the
orchestrator evidence pack and dashboard JSON. Conflict caps the label
at Watch. Deterministic label/score fallback means present data no
longer collapses to all-Insufficient when an LLM memo is empty.

### Required GitHub Actions secrets (Benjamin adds; never paste in chat)

Repo -> Settings -> Secrets and variables -> Actions -> New repository secret:

- `KOBO_TERMINAL_API_KEY`
- `MANSA_API_KEY`
- `NGN_MARKET_API_KEY`

Workflow env mapping needed in `.github/workflows/daily_analysis.yml`
pipeline step (workflow file is integration-locked; apply via GitHub
browser editor):

```yaml
        env:
          KOBO_TERMINAL_API_KEY: ${{ secrets.KOBO_TERMINAL_API_KEY }}
          MANSA_API_KEY: ${{ secrets.MANSA_API_KEY }}
          NGN_MARKET_API_KEY: ${{ secrets.NGN_MARKET_API_KEY }}
```

Without these secrets the pipeline logs a clear NGX-DATA warning and
falls back to legacy CSVs; it does not fabricate NGX prices.

## News context sources

Order: NGX filings/disclosures (truth) -> BusinessDay markets/company
coverage (businessday.ng RSS) -> Google News headlines -> social last.
BusinessDay headlines are sentiment/context only and never override a
consensus Conflict or filing evidence.


## Licence note before sharing or commercial use (2027-01-02)

Equity Lens is currently a personal research/education desk shared
with a small circle. Before wider public redistribution, charging,
advertising, or building a product on vendor-derived prices, verify in
writing: Kobo Terminal, Mansa API and NGN Market free-tier display /
redistribution terms; NGX market-data licensing for derived display;
BusinessDay headline/link use; and Nigerian SEC positioning as general
education, not personalised investment advice or a paid tip service.
Free tiers are assumed personal-research only until proven otherwise.
Daily snapshots store derived fields only for the same reason.
