"""Multi-source consensus.

Kobo Terminal and Mansa are treated as ONE pipeline (sister products,
identical watchlist prices/volumes in live tests). NGN Market is the
independent check. NGX filings are source of truth for material facts.
"""
from dataclasses import dataclass
from statistics import median
from .labels import Confidence

PRICE_TOLERANCE_PCT = 0.5
VOLUME_TOLERANCE_PCT = 2.0
SHARES_TOLERANCE_PCT = 1.0

@dataclass
class Consensus:
    value: float | None
    confidence: Confidence
    spread_pct: float | None
    sources: dict

def _spread(values):
    lo, hi = min(values), max(values)
    return None if lo == 0 else (hi - lo) / lo * 100

def price_consensus(kobo_mansa_price, ngn_price):
    """Accept only when the two independent pipelines agree within 0.5%."""
    sources = {"kobo_mansa": kobo_mansa_price, "ngn_market": ngn_price}
    if kobo_mansa_price is None or ngn_price is None:
        present = [v for v in sources.values() if v is not None]
        return Consensus(present[0] if present else None,
                         Confidence.LOW if present else Confidence.CONFLICT,
                         None, sources)
    spread = _spread([kobo_mansa_price, ngn_price])
    if spread <= PRICE_TOLERANCE_PCT:
        return Consensus(median([kobo_mansa_price, ngn_price]),
                         Confidence.MEDIUM, spread, sources)
    return Consensus(None, Confidence.CONFLICT, spread, sources)

def volume_consensus(kobo_mansa_volume, ngn_volume):
    """Liquidity gates use the lower figure to stay conservative."""
    sources = {"kobo_mansa": kobo_mansa_volume, "ngn_market": ngn_volume}
    present = [v for v in sources.values() if v is not None]
    if len(present) < 2:
        return Consensus(present[0] if present else None, Confidence.LOW, None, sources)
    spread = _spread(present)
    conf = Confidence.MEDIUM if spread <= VOLUME_TOLERANCE_PCT else Confidence.CONFLICT
    return Consensus(min(present), conf, spread, sources)
