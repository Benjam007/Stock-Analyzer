"""Equity Lens NGX data layer: Kobo/Mansa (ONE pipeline) + NGN Market.

Replaces Yahoo ``*.LG`` / Investing.com scraping for NGX names. Keys come
only from environment variables / GitHub Actions secrets:
KOBO_TERMINAL_API_KEY, MANSA_API_KEY, NGN_MARKET_API_KEY.

Independence rule (verified 2026-12-31): Kobo Terminal and Mansa are
sister products returning identical prices/volumes, so together they are
ONE witness. NGN Market is the independent check. NGX filings remain the
source of truth for material facts (shares, dividends, offers, director
dealings); vendor fields are delayed research inputs, not advice.

Consensus: price agrees within 0.5% -> Medium confidence, median price.
Material disagreement -> Conflict (label capped at Watch, never scored
as an entry). One pipeline only -> Low. Volume/value use the lower
(conservative) figure for liquidity gates.
"""

import os
from datetime import datetime, timezone
from statistics import median
from typing import Any, Dict, Iterable, List, Optional

import requests

ALIASES = {"WAPCO": "HBMNG", "FBNH": "FIRSTHOLDCO", "ZENITH": "ZENITHBANK"}
UA = "EquityLens/0.2 (+personal research; NGX consensus)"


def canonical(symbol: str) -> str:
    s = (symbol or "").strip().upper()
    return ALIASES.get(s, s)


def _num(v: Any) -> Optional[float]:
    try:
        if v is None or v == "":
            return None
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _get(url: str, headers: Dict[str, str]) -> Any:
    r = requests.get(url, headers={**headers, "User-Agent": UA},
                     timeout=25, verify=True, allow_redirects=False)
    r.raise_for_status()
    return r.json()


def _rows(payload: Any) -> List[Dict[str, Any]]:
    """Tolerate vendor envelope differences without guessing fields."""
    if isinstance(payload, list):
        return [x for x in payload if isinstance(x, dict)]
    if isinstance(payload, dict):
        for key in ("stocks", "data", "companies", "results", "items"):
            v = payload.get(key)
            if isinstance(v, list):
                return [x for x in v if isinstance(x, dict)]
            if isinstance(v, dict):
                inner = _rows(v)
                if inner:
                    return inner
    return []


def _norm(vendor: str, r: Dict[str, Any]) -> Dict[str, Any]:
    price = _num(r.get("current_price", r.get("price")))
    prev = _num(r.get("previous_close", r.get("prev_close")))
    change = _num(r.get("change_percent", r.get("price_change_percent",
                    r.get("change_pct"))))
    if change is None and price and prev:
        change = (price - prev) / prev * 100
    volume = _num(r.get("volume"))
    value = _num(r.get("value", r.get("value_traded")))
    if value is None and price and volume:
        value = price * volume
    return {
        "vendor": vendor,
        "symbol": canonical(r.get("symbol") or r.get("ticker") or ""),
        "name": r.get("name") or "",
        "price": price, "prev_close": prev, "change_pct": change,
        "open": _num(r.get("open_price", r.get("open"))),
        "high": _num(r.get("high_price", r.get("day_high", r.get("high")))),
        "low": _num(r.get("low_price", r.get("day_low", r.get("low")))),
        "volume": volume, "value_traded": value,
        "market_cap": _num(r.get("market_cap")),
        "shares_outstanding": _num(r.get("shares_outstanding")),
        "sector": r.get("sector") or "",
        "trade_date": str(r.get("trade_date") or r.get("last_updated")
                          or r.get("as_of") or "")[:10],
        "change_7d_pct": _num(r.get("pct_change_7d", r.get("change_7d_percent"))),
        "change_ytd_pct": _num(r.get("change_ytd_percent", r.get("change_ytd_pct"))),
        "change_1m_pct": _num(r.get("change_1m_percent")),
        "change_52w_pct": _num(r.get("change_52w_percent")),
        "high_52wk": _num(r.get("high_52wk")), "low_52wk": _num(r.get("low_52wk")),
    }


def fetch_kobo() -> Dict[str, Dict[str, Any]]:
    key = os.environ.get("KOBO_TERMINAL_API_KEY", "").strip()
    if not key:
        return {}
    payload = _get("https://koboterminal.com/api/ngxdata/stocks",
                   {"X-API-Key": key})
    return {r["symbol"]: r for r in (_norm("kobo", x) for x in _rows(payload))
            if r["symbol"] and r["price"]}


def fetch_mansa() -> Dict[str, Dict[str, Any]]:
    key = os.environ.get("MANSA_API_KEY", "").strip()
    if not key:
        return {}
    payload = _get("https://mansaapi.com/api/v1/markets/exchanges/NGX/stocks?limit=250",
                   {"Authorization": f"Bearer {key}"})
    return {r["symbol"]: r for r in (_norm("mansa", x) for x in _rows(payload))
            if r["symbol"] and r["price"]}


def fetch_ngn_market() -> Dict[str, Dict[str, Any]]:
    key = os.environ.get("NGN_MARKET_API_KEY", "").strip()
    if not key:
        return {}
    payload = _get("https://api.ngnmarket.com/v1/companies?limit=250",
                   {"Authorization": f"Bearer {key}"})
    return {r["symbol"]: r for r in (_norm("ngn_market", x) for x in _rows(payload))
            if r["symbol"] and r["price"]}


def _spread_pct(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if not a or not b:
        return None
    return abs(a - b) / ((a + b) / 2) * 100


def consensus_row(symbol: str, pipeline_a: Optional[Dict[str, Any]],
                  pipeline_b: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Merge the two independent pipelines for one ticker."""
    rows = [r for r in (pipeline_a, pipeline_b) if r]
    if not rows:
        return None
    prices = [r["price"] for r in rows if r.get("price")]
    spread = _spread_pct(pipeline_a and pipeline_a.get("price"),
                         pipeline_b and pipeline_b.get("price"))
    if pipeline_a and pipeline_b:
        confidence = "Medium" if (spread is not None and spread <= 0.5) else "Conflict"
    else:
        confidence = "Low"
    base = dict(pipeline_a or pipeline_b)
    # Fill gaps from the other pipeline; never overwrite with None.
    for r in rows:
        for k, v in r.items():
            if base.get(k) in (None, "") and v not in (None, ""):
                base[k] = v
    volumes = [r["volume"] for r in rows if r.get("volume")]
    values = [r["value_traded"] for r in rows if r.get("value_traded")]
    base.update({
        "symbol": canonical(symbol),
        "price": median(prices) if prices else None,
        "volume": min(volumes) if volumes else None,          # conservative
        "value_traded": min(values) if values else None,      # conservative
        "confidence": confidence,
        "price_spread_pct": round(spread, 3) if spread is not None else None,
        "sources": [r["vendor"] for r in rows],
        "source_prices": {r["vendor"]: r["price"] for r in rows},
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
    })
    if base.get("price") and base.get("prev_close"):
        base["change_pct"] = (base["price"] - base["prev_close"]) / base["prev_close"] * 100
    return base


def fetch_ngx_consensus(symbols: Iterable[str]) -> Dict[str, Dict[str, Any]]:
    """One call per vendor for the whole watchlist (free-tier friendly).

    Kobo first; Mansa only as same-pipeline fallback if Kobo is absent or
    fails. NGN Market always the independent check when its key exists.
    Returns {} when no NGX keys are configured, so callers can fall back
    honestly instead of fabricating data.
    """
    wanted = [canonical(s) for s in symbols]
    pipeline_a: Dict[str, Dict[str, Any]] = {}
    for fetch in (fetch_kobo, fetch_mansa):  # same pipeline: stop at first success
        try:
            pipeline_a = fetch()
        except Exception as e:  # vendor down/401: try sister, then NGN only
            print(f"[NGX-DATA] {fetch.__name__} failed: {e}")
            pipeline_a = {}
        if pipeline_a:
            break
    try:
        pipeline_b = fetch_ngn_market()
    except Exception as e:
        print(f"[NGX-DATA] NGN Market failed: {e}")
        pipeline_b = {}
    if not pipeline_a and not pipeline_b:
        print("[NGX-DATA] No NGX vendor keys/data; NGX consensus unavailable "
              "(set KOBO_TERMINAL_API_KEY / MANSA_API_KEY / NGN_MARKET_API_KEY)")
        return {}
    out = {}
    for sym in wanted:
        row = consensus_row(sym, pipeline_a.get(sym), pipeline_b.get(sym))
        if row:
            out[sym] = row
    conf = {}
    for r in out.values():
        conf[r["confidence"]] = conf.get(r["confidence"], 0) + 1
    print(f"[NGX-DATA] consensus {len(out)}/{len(wanted)} NGX names, confidence={conf}")
    return out
