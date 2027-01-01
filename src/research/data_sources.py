"""NGX data-layer stubs: Kobo/Mansa + NGN Market consensus.

Design only. No live calls, no keys in code. Keys must come from
environment variables / GitHub Actions secrets:
KOBO_TERMINAL_API_KEY, MANSA_API_KEY, NGN_MARKET_API_KEY.

Kobo Terminal and Mansa are one pipeline; NGN Market is the independent
check; NGX filings are source of truth for material facts.
See docs/DATA_SOURCES.md for consensus rules.
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class VendorSnapshot:
    vendor: str  # "kobo" | "mansa" | "ngn_market"
    ticker: str
    trade_date: str
    retrieved_at: str
    price: Optional[float]
    volume: Optional[float]
    value_traded: Optional[float]
    shares_outstanding: Optional[float]
    raw_ref: str  # path/id of stored raw response, never the key


def fetch_kobo_watchlist(tickers):
    """TODO: GET Kobo stocks endpoint with X-API-Key header from env."""
    raise NotImplementedError("Wire after secrets + licence check")


def fetch_ngn_market_watchlist(tickers):
    """TODO: GET NGN Market companies endpoint with bearer key from env."""
    raise NotImplementedError("Wire after secrets + licence check")


def consensus_row(kobo_row, ngn_row):
    """Apply docs/DATA_SOURCES.md rules; return label + reasons.

    Price agreement within 0.5% and volume within 2% for same trade date,
    otherwise Conflict. Sentiment/news never overrides a Conflict.
    """
    raise NotImplementedError("Use src/research/consensus.py rules")
