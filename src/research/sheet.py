"""Research-sheet generator (Phase 3).

Accepts vendor snapshot dicts keyed by ticker. No live API calls and
no API keys: callers fetch snapshots elsewhere and pass plain dicts.

Expected per-ticker fields (all optional except ticker):
  name, kobo_mansa_price, ngn_price, kobo_mansa_volume, ngn_volume,
  value_traded, market_cap, ytd_pct, has_fundamentals,
  dilution_event, distress, crowd_phase
"""
from .consensus import price_consensus, volume_consensus
from .gates import apply_gates, liquidity_flag
from .labels import Confidence, ResearchLabel

def build_row(ticker, snap):
    price = price_consensus(snap.get("kobo_mansa_price"), snap.get("ngn_price"))
    volume = volume_consensus(snap.get("kobo_mansa_volume"), snap.get("ngn_volume"))
    liquidity = liquidity_flag(snap.get("value_traded"))
    gate = apply_gates(
        has_fundamentals=bool(snap.get("has_fundamentals")),
        liquidity=liquidity,
        dilution_event=bool(snap.get("dilution_event")),
        distress=bool(snap.get("distress")),
        data_conflict=price.confidence is Confidence.CONFLICT,
    )
    return {
        "ticker": ticker,
        "company": snap.get("name"),
        "kobo_mansa_price": snap.get("kobo_mansa_price"),
        "ngn_price": snap.get("ngn_price"),
        "consensus_price": price.value,
        "price_spread_pct": price.spread_pct,
        "confidence": price.confidence.value,
        "volume_conservative": volume.value,
        "liquidity": liquidity,
        "market_cap": snap.get("market_cap"),
        "ytd_pct": snap.get("ytd_pct"),
        "crowd_phase": snap.get("crowd_phase", "Unknown"),
        "label": gate.label.value,
        "gate_reasons": gate.reasons,
        "next_verification": "quality, valuation, insider flow, risk, invalidation",
    }

def build_sheet(snapshots):
    """snapshots: dict ticker -> snapshot dict. Returns list of rows."""
    return [build_row(t, snapshots[t]) for t in sorted(snapshots)]
