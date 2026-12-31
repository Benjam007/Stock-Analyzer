# Fundamentals from filings

NGX issuer disclosures and company investor-relations filings are the source of truth. Vendor ratios are screening hints only.

For each company record period end, source URL, retrieval time, revenue, EPS, operating cash flow, debt, equity, book value, dividends, shares outstanding and sector metrics. Freeze scoring after rights issues, public offers, bonus issues, reconstructions or suspensions until share count and adjusted price history are verified.

Sector templates live in `src/research/fundamentals.py`. Quality and valuation are scored separately in `src/research/scoring.py`; sentiment cannot override hard gates.
