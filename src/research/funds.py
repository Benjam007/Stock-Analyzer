"""Nigerian money-market / mutual fund tracker.

Primary source: SEC Nigeria weekly Net Asset Value for Collective
Investment Schemes workbook (xlsx). The pipeline discovers the newest
workbook link on the SEC year page, downloads it, and extracts money
market funds. If SEC is unreachable or the workbook layout changes, a
curated dated seed is published instead, clearly flagged stale. Yields
are never invented: every figure carries its SEC week-ended date.
"""
import io
import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from urllib.parse import urljoin

SEC_YEAR_URL = (
    "https://sec.gov.ng/for-operators/keep-track-of-capital-market-data/"
    "net-asset-value-data/weekly-net-asset-value-for-cis/{year}-weekly-nav-for-cis/"
)
UA = {"User-Agent": "EquityLens/1.0 (+SEC weekly NAV funds tracker)"}

# Curated access notes. Minimums change; anything not verified against a
# manager factsheet is shown as "verify with manager", never as fact.
ACCESS = {
    "stanbic ibtc money market": ("Stanbic IBTC Asset Management / BluNest app; also listed on some aggregators", "Often listed from ₦5,000 direct — verify current minimum with manager"),
    "arm money market": ("ARM Investment Managers / ARM Invest app; also on Cowrywise", "Often listed from ₦1,000 — verify current minimum with manager"),
    "united capital money market": ("United Capital Asset Management / InvestNow app; also on Cowrywise", "Verify current minimum with manager"),
    "coronation money market": ("Coronation Asset Management platform", "Verify current minimum with manager"),
    "guaranty trust money market": ("GT Fund Managers / GTBank channels", "Verify current minimum with manager"),
    "first asset money market": ("First Asset Management (FirstBank group)", "Verify current minimum with manager"),
    "first ally money market": ("First Ally Asset Management", "Verify current minimum with manager"),
    "axa mansard money market": ("AXA Mansard Investments", "Verify current minimum with manager"),
    "zenith money market": ("Zenith Asset Management", "Verify current minimum with manager"),
    "meristem money market": ("Meristem Wealth Management", "Verify current minimum with manager"),
    "fbnquest": ("FBNQuest Asset Management", "Verify current minimum with manager"),
}
FEATURED = [
    "stanbic ibtc money market", "arm money market", "united capital money market",
    "coronation money market", "guaranty trust money market",
    "first asset money market", "first ally money market",
    "axa mansard money market", "zenith money market", "meristem money market",
]

# Dated seed from SEC week ended 18 Dec 2026 (54 MMFs, ₦7.34trn).
# Used only when the live SEC fetch fails; flagged stale in the UI.
SEED_WEEK = "2026-12-18"
SEED = [
    ("Coronation Money Market Fund", "Coronation Asset Management Limited", 21.09, 188.1e9, 26983),
    ("First Ally Money Market Fund", "First Ally Asset Management Limited", 20.66, 20.4e9, 3836),
    ("United Capital Money Market Fund", "United Capital Asset Mgt. Ltd", 17.95, 284.5e9, 100000),
    ("Stanbic IBTC Money Market Fund", "Stanbic IBTC Asset Mgt. Limited", 17.05, 3.49e12, 418495),
    ("Guaranty Trust Money Market Fund", "Guaranty Trust Fund Managers", 16.98, 765.7e9, 88420),
    ("AXA Mansard Money Market Fund", "AXA Mansard Investments Limited", 16.83, 197.8e9, 43248),
    ("First Asset Money Market Fund", "First Asset Management Limited", 16.72, 800.3e9, 49543),
    ("ARM Money Market Fund", "ARM Investment Managers Limited", 16.43, 469.4e9, 92235),
    ("Zenith Money Market Fund", "Zenith Asset Management Ltd", 15.87, 181.7e9, 9898),
    ("Meristem Money Market Fund", "Meristem Wealth Management Limited", 19.28, 130.1e9, 10870),
]


def _norm(s):
    return re.sub(r"[^a-z0-9 ]", " ", str(s or "").lower()).strip()


def _enrich(fund):
    name = _norm(fund.get("name"))
    access, minimum = "Direct with fund manager; some funds also on Cowrywise and other aggregators", "Verify current minimum with manager"
    for key, val in ACCESS.items():
        if key in name:
            access, minimum = val
            break
    fund["access"] = access
    fund["minimum_note"] = minimum
    fund["featured"] = any(k in name for k in FEATURED)
    fund["risk"] = "Low relative to equities, not risk-free: not a bank deposit, not NDIC-insured. Yield moves weekly with T-bill/commercial-paper rates."
    fund["liquidity"] = "Usually redeemable in 1-3 business days; some funds penalise exit inside a minimum holding period. Check prospectus."
    return fund


class _Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self._href, self._text = [], None, []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self._href = dict(attrs).get("href")
            self._text = []

    def handle_data(self, data):
        if self._href:
            self._text.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self._href:
            self.links.append((self._href, " ".join(self._text).strip()))
            self._href = None


_MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july",
     "august", "september", "october", "november", "december"])}


def _parse_date(text):
    m = re.search(r"(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})", text or "")
    if not m or m.group(2).lower() not in _MONTHS:
        return None
    try:
        return datetime(int(m.group(3)), _MONTHS[m.group(2).lower()], int(m.group(1))).date()
    except ValueError:
        return None


def _fetch(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read(), resp.geturl()


def _latest_workbook():
    now = datetime.now(timezone.utc)
    candidates = []
    for year in (now.year, now.year - 1):
        page = SEC_YEAR_URL.format(year=year)
        try:
            raw, final = _fetch(page)
        except Exception as e:
            print(f"[FUNDS] SEC page {year} failed: {e}")
            continue
        parser = _Links()
        parser.feed(raw.decode("utf-8", "ignore"))
        for href, text in parser.links:
            if ".xls" not in href.lower() and ".xls" not in text.lower():
                continue
            date = _parse_date(text) or _parse_date(href)
            if date:
                candidates.append((date, urljoin(final, href), page))
    if not candidates:
        return None
    candidates.sort(reverse=True)
    return candidates[0]


def _num(v):
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    s = re.sub(r"[^0-9.\-]", "", str(v).replace(",", ""))
    try:
        return float(s) if s not in ("", "-", ".") else None
    except ValueError:
        return None


def _parse_workbook(raw):
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    funds = []
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        header_idx, cols = None, {}
        for i, row in enumerate(rows[:15]):
            cells = [_norm(c) for c in row]
            joined = " ".join(cells)
            if "fund" in joined and ("yield" in joined or "net asset" in joined or "nav" in joined):
                header_idx = i
                # SEC workbook has previous-week then current-week blocks.
                # Collect every match and prefer the current (second) block;
                # quoted MMF yield is Yield (YTD), NAV is NAV (N).
                found = {}
                for j, c in enumerate(cells):
                    if "fund name" in c or c == "fund" or "name of fund" in c:
                        found.setdefault("name", []).append(j)
                    elif "manager" in c:
                        found.setdefault("manager", []).append(j)
                    elif "yield" in c and "ytd" in c:
                        found.setdefault("yield", []).append(j)
                    elif c.startswith("nav") and ("n" in c.split() or "(n)" in str(row[j]).lower()):
                        found.setdefault("nav", []).append(j)
                    elif "bid price" in c and "(n)" in str(row[j]).lower():
                        found.setdefault("unit_price", []).append(j)
                    elif "unitholder" in c or "unit holder" in c:
                        found.setdefault("unitholders", []).append(j)
                    elif "type" in c or "category" in c:
                        found.setdefault("type", []).append(j)
                for k, idxs in found.items():
                    cols[k] = idxs[1] if len(idxs) > 1 else idxs[0]
                if "yield" not in cols:  # fallback: any yield column, current block
                    ys = [j for j, c in enumerate(cells) if "yield" in c]
                    if ys:
                        cols["yield"] = ys[1] if len(ys) > 1 else ys[0]
                break
        if header_idx is None or "name" not in cols:
            continue
        category = ""
        for row in rows[header_idx + 1:]:
            if not row or all(c is None for c in row):
                continue
            name = str(row[cols["name"]] or "").strip()
            if not name:
                continue
            # Section heading rows (e.g. "Money Market Funds") set category.
            joined = " ".join(str(c) for c in row if c is not None)
            if _num(row[cols["yield"]]) is None if "yield" in cols else True:
                if "money market" in _norm(joined):
                    category = "money market"
                elif "fund" in _norm(joined) and len(joined) < 60:
                    category = _norm(joined)
                continue
            ftype = str(row[cols["type"]] or "") if "type" in cols else category
            if "money market" not in _norm(name) and "money market" not in _norm(ftype):
                continue
            y = _num(row[cols["yield"]]) if "yield" in cols else None
            if y is not None and y < 1:  # stored as fraction
                y = round(y * 100, 2)
            funds.append({
                "name": name,
                "manager": str(row[cols["manager"]] or "").strip() if "manager" in cols else "",
                "yield_pct": round(y, 2) if y is not None else None,
                "nav_ngn": _num(row[cols["nav"]]) if "nav" in cols else None,
                "unit_price": _num(row[cols["unit_price"]]) if "unit_price" in cols else None,
                "unitholders": int(_num(row[cols["unitholders"]])) if "unitholders" in cols and _num(row[cols["unitholders"]]) else None,
                "type": "Money market",
            })
    # Dedupe by name, keep richest row.
    best = {}
    for f in funds:
        k = _norm(f["name"])
        if k not in best or (f["yield_pct"] is not None and best[k]["yield_pct"] is None):
            best[k] = f
    return list(best.values())


def build_funds():
    now = datetime.now(timezone.utc)
    payload = None
    try:
        found = _latest_workbook()
        if found:
            week, url, page = found
            raw, _ = _fetch(url, timeout=60)
            funds = _parse_workbook(raw)
            if len(funds) >= 5:
                payload = {
                    "source": "SEC Nigeria weekly Net Asset Value for Collective Investment Schemes",
                    "source_url": page, "workbook_url": url,
                    "week_ended": week.isoformat(), "stale": (now.date() - week).days > 21,
                    "generated_at": now.isoformat(), "funds": funds,
                }
                print(f"[FUNDS] SEC week {week}: {len(funds)} money market funds")
    except Exception as e:
        print(f"[FUNDS] SEC fetch failed, using dated seed: {e}")
    if payload is None:
        payload = {
            "source": "Curated seed from SEC Nigeria weekly NAV table (live fetch unavailable this run)",
            "source_url": SEC_YEAR_URL.format(year=2026), "workbook_url": None,
            "week_ended": SEED_WEEK, "stale": True,
            "generated_at": now.isoformat(),
            "funds": [{"name": n, "manager": m, "yield_pct": y, "nav_ngn": nav,
                       "unit_price": None, "unitholders": u, "type": "Money market"}
                      for n, m, y, nav, u in SEED],
        }
        print(f"[FUNDS] seed week {SEED_WEEK}: {len(payload['funds'])} funds (stale-flagged)")
    for f in payload["funds"]:
        _enrich(f)
    payload["funds"].sort(key=lambda f: (not f["featured"], -(f["yield_pct"] or 0)))
    payload["count"] = len(payload["funds"])
    payload["note"] = ("Yield is the annualised rate each manager reported to SEC for that week. "
                       "It moves weekly, is not guaranteed, and is not a bank deposit. "
                       "Verify current yield, fees, minimum and redemption terms with the manager before investing.")
    payload["platform_savings"] = [
        {"platform":"OPay","product":"OWealth","rate_type":"Base rate (tiered)","rate_label":"Up to 15% p.a. on first ₦100,000, lower above (about 5-6% reported)","cap":"Headline rate capped to first ₦100,000; blended rate falls as balance grows. Example: ₦500,000 at 15% on first ₦100k + 5% on rest blends to about 7% p.a. gross.","lock":"Flexible, instant access reported","note":"Platform savings with OPay Microfinance Bank, not a money market fund. Rates change; verify tier and current rate in app. Interest may attract withholding tax."},
        {"platform":"OPay","product":"SafeBox","rate_type":"Base rate","rate_label":"Around 15-18% p.a. reported, varies by plan","cap":"Tier/cap may apply above set balances; verify in app","lock":"Set withdrawal days; breaking fee outside free days reported","note":"Discipline savings, not an MMF. Check free withdrawal dates and breaking fee before locking rent or fee money."},
        {"platform":"OPay","product":"Fixed Savings","rate_type":"Base rate (tenure ladder)","rate_label":"Up to about 18% p.a. for longer locks; shorter locks lower (about 15-17%)","cap":"Higher rate may apply only up to a balance cap, lower rate above; verify in app","lock":"Locked 7-365+ days; early break can forfeit interest and attract fee","note":"Only lock money you will not need before maturity. Confirm exact rate for your amount and tenure in app."},
        {"platform":"OPay","product":"Big Friday Fixed","rate_type":"PROMO rate, conditional","rate_label":"25% p.a. headline promo reported","cap":"Limited quota, per-user cap reported (figures vary by cycle, up to ₦5m in recent cycles); short lock reported 8 or 40 days","lock":"Friday-only window, locked, early withdrawal may not be allowed","note":"Promo, not base ROI and not guaranteed to repeat. 25% p.a. for 8 days on ₦100,000 is about ₦548 gross, not ₦25,000. Verify live terms, cap, quota and dates in app before joining."},
    ]
    payload["platforms"] = [
        {"name": "Cowrywise", "note": "Aggregator app: access several managers' mutual funds in one account, often from ₦1,000 depending on fund. Cowrywise is the platform; the fund is the investment. Fees may apply."},
        {"name": "Direct with manager", "note": "Stanbic IBTC, ARM, United Capital, Coronation, GT Fund Managers and others sell direct via app/website. Minimums and holding periods differ by fund."},
        {"name": "Bank channels", "note": "Some bank-group funds are sold through the parent bank app/branch. Confirm the exact fund name and manager, not just the bank brand."},
    ]
    return payload


def write_funds(output_folder):
    try:
        payload = build_funds()
    except Exception as e:  # never break the stock pipeline
        print(f"[FUNDS] failed entirely: {e}")
        return None
    os.makedirs(output_folder, exist_ok=True)
    path = os.path.join(output_folder, "funds.json")
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)
    os.replace(tmp, path)
    print(f"[FUNDS] wrote {path}: {payload['count']} funds, week {payload['week_ended']}, stale={payload['stale']}")
    return payload
