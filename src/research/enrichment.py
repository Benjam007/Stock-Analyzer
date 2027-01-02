"""Free enrichment: Kobo dividends, NGN disclosures, SEC EDGAR (US).

Quota-aware caching in <output>/enrichment.json (restored from gh-pages):
dividends refresh weekly, disclosures daily, SEC fundamentals weekly.
Vendor dividend/disclosure rows are pointers; NGX PDFs remain truth.
SEC companyfacts are filing data (public), with period/form provenance.
Fail-soft per symbol: stale cache beats a crashed pipeline.
"""
import json, os
from datetime import datetime, timezone, timedelta, date
import requests
from .data_sources import canonical

UA = "EquityLens/1.0 (personal research; messagebenvia@gmail.com)"
CACHE_URL = "https://raw.githubusercontent.com/Benjam007/Stock-Analyzer/gh-pages/data/enrichment.json"
US_CIK = {"AAPL": 320193, "MSFT": 789019, "NVDA": 1045810, "TSLA": 1318605, "AMD": 2488}

def _now(): return datetime.now(timezone.utc)
def _parse_ts(s):
    try: return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception: return None
def _stale(entry, hours):
    ts = _parse_ts((entry or {}).get("fetched_at"))
    return ts is None or (_now() - ts) > timedelta(hours=hours)
def _get(url, headers=None):
    r = requests.get(url, headers={"User-Agent": UA, **(headers or {})},
                     timeout=25, verify=True, allow_redirects=False)
    r.raise_for_status(); return r.json()

def _load_cache(output_folder):
    path = os.path.join(output_folder, "enrichment.json")
    try:
        with open(path, encoding="utf-8") as f: return json.load(f) or {}
    except Exception:
        pass
    try:  # restore last deployed cache so quotas survive CI fresh runs
        data = _get(CACHE_URL)
        if isinstance(data, dict) and data:
            os.makedirs(output_folder, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f: json.dump(data, f, indent=2)
            print("[ENRICH] restored enrichment cache from gh-pages")
            return data
    except Exception as e:
        print(f"[ENRICH] cache restore skipped ({type(e).__name__})")
    return {}

def fetch_dividends(symbol, key):
    body = _get(f"https://koboterminal.com/api/ngxdata/dividends/{canonical(symbol)}",
                {"X-API-Key": key})
    rows = body.get("history") or []
    seen, clean = set(), []
    for r in rows:  # dedupe vendor duplicates: same pay date + amount
        k = (r.get("pay_date"), r.get("dividend_per_share"))
        if k in seen or r.get("dividend_per_share") is None: continue
        seen.add(k)
        clean.append({f: r.get(f) for f in ("ex_dividend_date", "record_date",
                      "pay_date", "dividend_per_share", "raw_declared_text")})
    cutoff = (date.today() - timedelta(days=365)).isoformat()
    ttm = sum(float(r["dividend_per_share"]) for r in clean
              if (r.get("ex_dividend_date") or "") >= cutoff)
    return {"fetched_at": _now().isoformat(), "source": "Kobo Terminal dividends (free); verify in NGX filing",
            "count": len(clean), "dps_ttm": round(ttm, 4) if clean else None,
            "latest": clean[0] if clean else None, "history": clean[:8]}

def fetch_disclosures(symbol, key):
    body = _get(f"https://api.ngnmarket.com/v1/companies/{canonical(symbol)}/disclosures?limit=8",
                {"Authorization": f"Bearer {key}"})
    rows = ((body.get("data") or {}).get("data") or [])
    clean = [{f: r.get(f) for f in ("title", "category", "submission_type",
              "document_url", "disclosed_at")} for r in rows]
    def latest(cat):
        return next((r for r in clean if r.get("category") == cat), None)
    return {"fetched_at": _now().isoformat(),
            "source": "NGN Market disclosure feed (free); document_url is the NGX PDF",
            "latest": clean[0] if clean else None,
            "latest_director_dealing": latest("director_dealings"),
            "latest_financial": next((r for r in clean if "financ" in
                str(r.get("category") or r.get("submission_type") or "").lower()), None),
            "items": clean}

def _fact(facts, taxonomy, concept, unit, annual=True):
    """Latest annual (or instant) fact for a concept, with provenance."""
    units = (((facts.get(taxonomy) or {}).get(concept) or {}).get("units") or {})
    rows = units.get(unit) or []
    if annual:
        rows = [r for r in rows if r.get("form") in ("10-K", "20-F", "40-F")
                and r.get("fp") == "FY"] or rows
    rows = [r for r in rows if r.get("val") is not None and r.get("end")]
    if not rows: return None
    r = max(rows, key=lambda x: (x["end"], x.get("filed") or ""))
    return {"value": r["val"], "period_end": r["end"], "form": r.get("form"),
            "filed": r.get("filed"), "accession": r.get("accn")}

def fetch_us_sec(symbol):
    cik = US_CIK.get(symbol)
    if not cik: return None
    body = _get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    facts = body.get("facts") or {}
    def f(concept, unit="USD", tax="us-gaap", annual=True):
        return _fact(facts, tax, concept, unit, annual)
    eps = f("EarningsPerShareDiluted", "USD/shares")
    revenue = f("RevenueFromContractWithCustomerExcludingAssessedTax") or f("Revenues")
    ocf = f("NetCashProvidedByUsedInOperatingActivities")
    equity = f("StockholdersEquity", annual=False)
    debt_lt = f("LongTermDebtNoncurrent", annual=False)
    debt_cur = f("DebtCurrent", annual=False) or f("LongTermDebtCurrent", annual=False)
    shares = f("EntityCommonStockSharesOutstanding", "shares", "dei", annual=False)
    div_paid = f("PaymentsOfDividendsCommonStock") or f("PaymentsOfDividends")
    debt = None
    if debt_lt or debt_cur:
        debt = (debt_lt or {}).get("value", 0) + (debt_cur or {}).get("value", 0)
    return {"fetched_at": _now().isoformat(), "source": "SEC EDGAR companyfacts (filing XBRL)",
            "cik": cik, "eps_diluted_annual": eps, "revenue_annual": revenue,
            "operating_cash_flow_annual": ocf, "equity": equity,
            "total_debt": debt, "shares_outstanding": shares,
            "dividends_paid_annual": div_paid}

def get_enrichment(output_folder, ngx_symbols, us_symbols):
    cache = _load_cache(output_folder)
    divs = cache.setdefault("dividends", {}); discs = cache.setdefault("disclosures", {})
    secs = cache.setdefault("us_sec", {})
    kobo = os.environ.get("KOBO_TERMINAL_API_KEY", "").strip()
    ngn = os.environ.get("NGN_MARKET_API_KEY", "").strip()
    changed = {"dividends": 0, "disclosures": 0, "us_sec": 0}
    for sym in ngx_symbols:
        sym = canonical(sym)
        if kobo and _stale(divs.get(sym), 24 * 7):
            try: divs[sym] = fetch_dividends(sym, kobo); changed["dividends"] += 1
            except Exception as e: print(f"[ENRICH] dividends {sym} failed ({type(e).__name__}); keeping cache")
        if ngn and _stale(discs.get(sym), 20):
            try: discs[sym] = fetch_disclosures(sym, ngn); changed["disclosures"] += 1
            except Exception as e: print(f"[ENRICH] disclosures {sym} failed ({type(e).__name__}); keeping cache")
    for sym in us_symbols:
        if _stale(secs.get(sym), 24 * 7):
            try:
                got = fetch_us_sec(sym)
                if got: secs[sym] = got; changed["us_sec"] += 1
            except Exception as e: print(f"[ENRICH] SEC {sym} failed ({type(e).__name__}); keeping cache")
    cache["updated_at"] = _now().isoformat()
    try:
        os.makedirs(output_folder, exist_ok=True)
        with open(os.path.join(output_folder, "enrichment.json"), "w", encoding="utf-8") as fh:
            json.dump(cache, fh, indent=2)
    except Exception as e:
        print(f"[ENRICH] cache save failed: {e}")
    print(f"[ENRICH] refreshed {changed}; cached dividends={len(divs)} disclosures={len(discs)} us_sec={len(secs)}")
    return cache
