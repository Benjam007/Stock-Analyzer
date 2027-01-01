# Fundamentals from filings

NGX issuer disclosures and company investor-relations filings are the source of truth. Vendor ratios are screening hints only.

For each company record period end, source URL, retrieval time, revenue, EPS, operating cash flow, debt, equity, book value, dividends, shares outstanding and sector metrics. Freeze scoring after rights issues, public offers, bonus issues, reconstructions or suspensions until share count and adjusted price history are verified.

Sector templates live in `src/research/fundamentals.py`. Quality and valuation are scored separately in `src/research/scoring.py`; sentiment cannot override hard gates.


## Filing checklist and data structure (2027-01-02)

Machine-readable records live in `data/fundamentals.json`:

```json
{"records":[{"symbol":"ZENITHBANK","period_end":"2026-09-30",
"source_url":"NGX/company filing URL","retrieved_at":"2027-01-02",
"revenue":null,"eps":null,"operating_cash_flow":null,"net_income":null,
"total_debt":null,"equity":null,"book_value_per_share":null,
"dividend_per_share":null,"shares_outstanding":null,
"sector_metrics":{},"notes":""}]}
```

Rules:
- One record per symbol per period. Never backfill a later-known figure
  into an earlier signal date.
- `source_url` and `retrieved_at` are mandatory for a record to count.
- Null means not yet verified. It is never treated as zero.
- Dashboard Fundamental tab shows filing completeness and the sector
  checklist as "Verify in filing" until a record is loaded.
- Banks: capital adequacy, NPL ratio, cost-to-income, dividend cover,
  loan growth vs deposits. Insurance: combined/claims ratio, premium
  growth, investment-income quality, recapitalisation, dividend cover.
  Others: revenue/EPS trend, operating cash flow, debt/finance costs,
  dividend history/cover, governance and related-party flags.
- Freeze scoring after rights/public offers, bonus issues,
  reconstructions or suspensions until share count and adjusted
  history are verified.
