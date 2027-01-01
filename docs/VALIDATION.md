# Validation and paper portfolio

No label is trusted until it survives walk-forward testing and a live paper diary.

Record every signal with date, symbol, label, price, thesis, invalidation, crowd phase and source confidence. Paper trades include fees and reason. Review monthly: hit rate, average win/loss, drawdown, calibration, benchmark comparison and whether exits were actually possible at quoted liquidity.

Backtests must use point-in-time fundamentals, adjusted prices, fees, spreads, slippage, NGX price limits and delayed exits. Compare with the NGX index and Treasury-bill/money-market opportunity cost.


## In-app paper diary and daily snapshots (2027-01-02)

- The dashboard Paper diary is local-device only: date, symbol, label,
  price, crowd phase, confidence, thesis, invalidation, review date and
  outcome. Export JSON for backup; nothing is published.
- The pipeline writes derived daily snapshots to
  `dashboard/public/data/snapshots.json` (one row per symbol per UTC
  date, capped at 365 days) and restores the deployed file from
  gh-pages at the start of the next run so history accumulates across
  ephemeral CI runs. Snapshots contain derived fields only, no raw
  vendor payloads and no personal holdings.
- Review Entry zone / Research deeper labels against snapshots after
  30/90 days with fees, spread, slippage, price limits and benchmark
  comparison before any ML probability is displayed.
