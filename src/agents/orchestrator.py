import os
import json
import time
import requests
import xml.etree.ElementTree as ET
import pandas as pd
import numpy as np
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Dict, Any, List, Optional

from src.agents.base_agent import BaseAgent, ProviderRateLimitError
from src.research.data_sources import canonical as ngx_canonical
import math, re

LABELS = ("Watch", "Research deeper", "Entry zone", "Avoid", "Insufficient data")

def parse_metadata(report):
    """Robust LLM metadata parse: free models return null content, prose
    around JSON, or partial blocks. Never raise; return {} on failure."""
    if not report or not isinstance(report, str):
        return {}
    candidates = re.findall(r"```(?:json)?\s*(\{.*?\})\s*```", report, re.S)
    if not candidates:
        m = re.search(r"\{[^{}]*\"recommendation\"[^{}]*\}", report, re.S)
        candidates = [m.group(0)] if m else []
    for cand in candidates:
        try:
            meta = json.loads(cand)
        except Exception:
            continue
        if isinstance(meta, dict) and meta:
            return meta
    return {}

def _score(v, default):
    try:
        return max(1, min(10, round(float(v))))
    except (TypeError, ValueError):
        return default

def deterministic_assessment(tech, snapshot, is_ngx, history_days):
    """Evidence-first label/scores so present data never collapses to
    all-Insufficient. Entry zone is deliberately hard to earn."""
    price = tech.get("current_price") or 0
    rsi = tech.get("rsi", 50) or 50
    vol = tech.get("volatility", 0) or 0
    conf = (snapshot or {}).get("confidence")
    value = (snapshot or {}).get("value_traded") or 0
    change = abs((snapshot or {}).get("change_pct") or 0)
    liquid = (not is_ngx) or value >= 50_000_000
    trend = price >= (tech.get("sma_20") or price) if history_days >= 20 else None
    tech_s = 5 + (1 if trend else -1 if trend is False else 0) + (1 if 40 <= rsi <= 65 else -1 if rsi > 75 or rsi < 25 else 0)
    fund_s = 6 if conf == "Medium" else 5 if conf == "Low" or not is_ngx else 4
    sent_s = 6 if change >= 2 else 5
    risk_s = 7 if liquid and vol < 60 else 5 if liquid else 3
    overall = round((tech_s + fund_s + sent_s + risk_s) / 4)
    if not price:
        label = "Insufficient data"
    elif conf == "Conflict":
        label = "Watch"  # vendor disagreement: recheck at close, do not score entry
    elif not liquid:
        label = "Watch"
    elif conf in ("Medium", None) and trend and 35 <= rsi <= 62 and change < 7 and history_days >= 20:
        label = "Entry zone"
    elif overall >= 6 or conf == "Medium":
        label = "Research deeper"
    else:
        label = "Watch"
    return {"recommendation": label, "technical_score": _score(tech_s,5),
            "fundamental_score": _score(fund_s,5), "sentiment_score": _score(sent_s,5),
            "risk_score": _score(risk_s,5), "overall_rating": _score(overall,5)}


def _clean_text(value, fallback="Not available in this run"):
    """Human-readable memo text: never leak Python None/nan/list/dict reprs."""
    if value is None:
        return fallback
    if isinstance(value, (list, tuple, set)):
        vals=[_clean_text(v,"") for v in value]
        vals=[v for v in vals if v]
        return ", ".join(vals) if vals else fallback
    if isinstance(value, dict):
        vals=[f"{k}: {_clean_text(v,'')}" for k,v in value.items() if _clean_text(v,"")]
        return "; ".join(vals) if vals else fallback
    text=str(value).strip()
    text=re.sub(r"(?i)\b(None|nan|NaN|inf|-inf)\b", fallback, text)
    text=text.replace("[]",fallback).replace("{}",fallback)
    text=re.sub(r"\s+"," ",text).strip(" ,;")
    return text or fallback

def _fmt_num(value, suffix="", fallback="not available"):
    try:
        if value is None or (isinstance(value,float) and (math.isnan(value) or math.isinf(value))):
            return fallback
        return f"{float(value):,.2f}{suffix}"
    except Exception:
        return _clean_text(value,fallback)

def _headline_key(item):
    title=re.sub(r"\s+-\s+[^-]{2,60}$","",str(item.get("title") or ""))
    title=re.sub(r"[^a-z0-9 ]","",title.lower())
    title=re.sub(r"\s+"," ",title).strip()
    return title

def normalize_headlines(items, limit=12):
    """Always-populated, deduped, newest-first headline records.

    Dedupe by normalised title and canonical link; prefer dated,
    BusinessDay and linked copies. Undated items sort last."""
    now=datetime.now(timezone.utc); by_key={}
    for raw in items or []:
        if not isinstance(raw,dict) or not str(raw.get("title") or "").strip():
            continue
        title=re.sub(r"\s+"," ",str(raw["title"])).strip()
        source=_clean_text(raw.get("source"),"News")
        publisher=_clean_text(raw.get("publisher"),"")
        if source=="Google News" and not publisher and " - " in title:
            title,publisher=[x.strip() for x in title.rsplit(" - ",1)]
        link=str(raw.get("link") or "").strip()
        published=raw.get("published_at") or raw.get("date")
        dt=raw.get("_dt")
        if dt is None and published:
            try:
                dt=datetime.fromisoformat(str(published).replace("Z","+00:00"))
            except Exception:
                try: dt=parsedate_to_datetime(str(published))
                except Exception: dt=None
        if dt is not None and dt.tzinfo is None: dt=dt.replace(tzinfo=timezone.utc)
        age=max(0,(now-dt).days) if dt else raw.get("age_days")
        try: age=int(age) if age is not None else None
        except Exception: age=None
        item={"title":title,"source":source,"publisher":publisher,"link":link,
              "published_at":dt.isoformat().replace("+00:00","Z") if dt else None,
              "date":dt.date().isoformat() if dt else None,"age_days":age,
              "stale":bool(age is not None and age>21)}
        keys=[_headline_key(item)]
        if link:
            keys.append(re.sub(r"[?#].*$","",link).rstrip("/").lower())
        rank=(1 if dt else 0,1 if source=="BusinessDay" else 0,1 if link else 0,len(title))
        existing=None
        for k in keys:
            if k and k in by_key: existing=by_key[k]; break
        if existing is None or rank>existing[0]:
            for k in keys:
                if k: by_key[k]=(rank,item)
    unique=[]
    seen_ids=set()
    for rank,item in by_key.values():
        if id(item) not in seen_ids:
            seen_ids.add(id(item)); unique.append(item)
    unique.sort(key=lambda x:(x["published_at"] is not None,x["published_at"] or "",x["source"]=="BusinessDay"),reverse=True)
    return unique[:limit]


_LEAK_STRONG = ("<think","</think","<reasoning","chain-of-thought","chain of thought","system prompt","you are an expert narrative","you are a helpful assistant","pipeline_context","deterministic technical metrics (computed in python","must output a final json","final json metadata block","the user wants me","we need to produce","i need to produce","as an ai language model","internal reasoning","hidden reasoning","analysis channel","<|channel|>","assistant to=self")
_LEAK_LINE = re.compile(r"(?i)^\s*(thinking|reasoning|internal monologue|scratchpad)\s*:|^\s*(system|developer|user|assistant)\s*:\s|```\s*json|\"recommendation\"\s*:|\"overall_rating\"\s*:|entry_range|target_1|target_2|stop_loss")
_RECO_RE = re.compile(r"(?i)(recommendation|research label|label|verdict|conclusion)\s*[:\-–]?\s*\**\s*(Watch|Research deeper|Entry zone|Avoid|Insufficient data)\b")
_BUYSELL_RE = re.compile(r"(?i)\b(strong buy|strong sell|buy now|sell now)\b")

def sanitize_memo(report, deterministic_label):
    """Return (clean, ok); ok=False => deterministic fallback. Strips
    think/reasoning blocks, JSON metadata, prompt echoes; rejects
    remaining leakage or a stated label contradicting deterministic."""
    if not report or not isinstance(report, str):
        return "", False
    text = re.sub(r"(?is)<(think|reasoning|analysis)>.*?</\1>", " ", report)
    text = re.sub(r"(?is)<(think|reasoning|analysis)>.*$", " ", text)
    text = re.sub(r"(?is)```(?:json)?\s*\{.*?\}\s*```", " ", text)
    if any(m in text.lower() for m in _LEAK_STRONG):
        return "", False
    text = "\n".join(ln for ln in text.splitlines() if not _LEAK_LINE.search(ln)).strip()
    text = re.sub(r"(?i)\b(None|nan|NaN|inf|-inf)\b", "not available", text)
    text = text.replace("[]", "not available").replace("{}", "not available")
    text = re.sub(r"(?im)^.*\b(computed in python|python dict|python list)\b.*$", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if len(text) < 200 or _BUYSELL_RE.search(text):
        return "", False
    norm = {next((L for L in LABELS if L.lower()==m.group(2).lower()), m.group(2))
            for m in _RECO_RE.finditer(text)}
    if len(norm) > 1 or (norm and deterministic_label not in norm):
        return "", False
    return text, True

def deterministic_memo(symbol, rec, tech, snapshot, fundamentals, headlines, reason):
    tech=tech or {}; snapshot=snapshot or {}
    if isinstance(headlines,(list,tuple)):
        heads=normalize_headlines(headlines,5)
        headline_lines=[f"- {h['source']}{' · '+h['date'] if h['date'] else ''}: {h['title']}" for h in heads]
    else:
        headline_lines=[]
        for line in str(headlines or "").splitlines():
            line=_clean_text(line.lstrip("- "),"")
            if line and "No recent news" not in line:
                headline_lines.append(f"- {line}")
        headline_lines=headline_lines[:5]
    if not headline_lines:
        headline_lines=["- No dated headline was available in this run; check NGX disclosures and BusinessDay before relying on sentiment."]
    fundamental_lines=[]
    for line in str(fundamentals or "").splitlines():
        line=_clean_text(line.lstrip("- "),"")
        if line and not line.startswith(("Stock:","Consensus vendor","Earnings, dividend")):
            fundamental_lines.append(f"- {line}")
    if not fundamental_lines:
        fundamental_lines=["- Filing fundamentals were not in this feed; verify earnings, cash flow, debt and dividend cover in the latest NGX filing."]
    return "\n".join([
        f"## {symbol} research memo",
        "",
        f"**Research label: {rec}.** {_clean_text(reason)}",
        "",
        "Research and education only, not financial advice.",
        "",
        "### Technical picture",
        f"- Latest price in data file: {_fmt_num(tech.get('current_price'))}",
        f"- RSI-14: {_fmt_num(tech.get('rsi'))}; annualised volatility: {_fmt_num(tech.get('volatility'),'%')}",
        f"- Vendor consensus: {_clean_text(snapshot.get('confidence'),'not available')} from {_clean_text(snapshot.get('sources'))}; value traded: {_fmt_num(snapshot.get('value_traded'))}",
        "",
        "### Fundamental evidence",
        *fundamental_lines[:6],
        "",
        "### Sentiment and headlines",
        *headline_lines,
        "",
        "### Next verification",
        "- Latest NGX filing and results, dividend cover, insider dealings, liquidity and closing-price consensus before any decision.",
        "- Treat missing fields as unknown, never as zero.",
    ]) + "\n"


def clean_nan(obj):
    """Recursively convert float('nan') or float('inf') to 0.0 in lists and dicts to keep JSON valid."""
    if isinstance(obj, dict):
        return {k: clean_nan(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_nan(x) for x in obj]
    elif isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return 0.0
    return obj

class Orchestrator(BaseAgent):
    """
    Orchestrates the multi-agent analysis pipeline.
    Runs agents, compiles reports, and acts as the Narrative Agent to write final summaries.
    """
    
    SYSTEM_PROMPT = """You are an expert Narrative & Portfolio Manager AI Agent.
Your job is to synthesize deterministic metrics, fundamental data and headlines into a research memo. Research/education only, not financial advice.
Output ONLY the final memo. Never output reasoning, thinking, planning, prompt text or internal instructions.
Your final memo must be formatted in clean Markdown and include:

1. **Executive Summary**: Research label (Watch / Research deeper / Entry zone / Avoid / Insufficient data) and key reasons.
2. **Technical Setup**: What the deterministic metrics say; entry/target/stop only if evidence supports them, else N/A.
3. **Fundamental Health vs. Sector**: Brief verdict on financial strength and valuation.
4. **Sentiment & Market Narrative**: What the news flows and public sentiment suggest.
5. **Risk Warnings & Guidelines**: Standardized risk description and size/execution guidelines.

Also, you MUST output a final JSON metadata block at the very end of your response, enclosed in ```json and ```, with these exact keys:
{
  "recommendation": "Watch" | "Research deeper" | "Entry zone" | "Avoid" | "Insufficient data",
  "technical_score": 1-10,
  "fundamental_score": 1-10,
  "sentiment_score": 1-10,
  "risk_score": 1-10,
  "overall_rating": 1-10,
  "entry_range": "e.g., $150.00 - $155.00",
  "target_1": "e.g., $175.00",
  "target_2": "e.g., $190.00",
  "stop_loss": "e.g., $142.00"
}
"""
    
    def __init__(self, model_name: Optional[str] = None):
        super().__init__(
            name="Narrative Portfolio Manager Agent",
            system_prompt=self.SYSTEM_PROMPT,
            model_name=model_name
        )
        # No per-lens LLM agents: deterministic metrics first, ONE synthesis
        # call per stock (free-tier budget). See docs/LLM_PROVIDERS.md.
        
    _feed_cache = {}
    def _fetch_feed(self, url):
        if url in self._feed_cache: return self._feed_cache[url]
        items=[]
        for attempt,ua in enumerate(("EquityLens/0.3 (+personal research)",
                                     "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36")):
          try:
            r=requests.get(url,timeout=12,verify=True,headers={"User-Agent":ua,"Accept":"application/rss+xml, application/xml, text/xml"})
            if r.status_code!=200:
                print(f"  [WARNING] News feed HTTP {r.status_code} attempt {attempt+1} ({url[:70]})")
                continue
            if True:
                root=ET.fromstring(r.content)
                source="BusinessDay" if "businessday.ng" in url else "Google News"
                for item in root.findall('.//item')[:25]:
                    def tx(tag):
                        el=item.find(tag); return (el.text or "").strip() if el is not None else ""
                    title,link,pub=tx('title'),tx('link'),tx('pubDate')
                    if not title: continue
                    # Google News appends " - Publisher"; keep publisher as source detail
                    pub_src=""
                    if source=="Google News" and " - " in title:
                        title,pub_src=title.rsplit(" - ",1)
                    dt=None
                    try: dt=parsedate_to_datetime(pub)
                    except Exception: pass
                    if dt and dt.tzinfo is None: dt=dt.replace(tzinfo=timezone.utc)
                    items.append({"title":title.strip(),"link":link,"source":source,
                      "publisher":pub_src.strip(),"published_at":dt.isoformat() if dt else None,
                      "_dt":dt})
          except Exception as e:
            print(f"  [WARNING] News feed failed attempt {attempt+1} ({url[:60]}): {e}")
          if items: break
        # Never cache an empty/failed feed: a transient block must not
        # zero headlines for every later stock sharing the feed.
        if items: self._feed_cache[url]=items
        return items

    def fetch_news_items(self, symbol, name, is_ngx):
        """Structured headlines: BusinessDay first for NGX, Google second.
        Dates parsed, duplicates removed by normalised title/link, newest
        first, stale (>21d) flagged. Filings remain truth."""
        # Autonomy/freshness: shared BusinessDay markets feed (cached once
        # per run) + Google News restricted to last 14 days first. The old
        # per-stock BusinessDay search returned old articles and hammered
        # the site 34x/run; use it only when fresh coverage is thin.
        keys=[symbol.lower(),name.split()[0].lower()] if name else [symbol.lower()]
        raw=[]
        if is_ngx:
            for it in self._fetch_feed("https://businessday.ng/markets/feed/"):
                if any(k in it["title"].lower() for k in keys): raw.append(it)
        query=f'"{name}" OR {symbol}'+(" NGX OR Nigeria when:14d" if is_ngx else " stock when:14d")
        raw.extend(self._fetch_feed(f"https://news.google.com/rss/search?q={requests.utils.quote(query)}&hl=en-NG&gl=NG&ceid=NG:en"))
        heads=normalize_headlines(raw,12)
        fresh=[h for h in heads if h.get("age_days") is not None and h["age_days"]<=14]
        if is_ngx and len(fresh)<2:
            q=requests.utils.quote(name)
            raw.extend(self._fetch_feed(f"https://businessday.ng/?s={q}&feed=rss2"))
            heads=normalize_headlines(raw,12)
        if not heads:
            alt=[f"https://news.google.com/rss/search?q={requests.utils.quote(name+' Nigeria stock when:30d')}&hl=en-NG&gl=NG&ceid=NG:en",
                 f"https://news.google.com/rss/search?q={requests.utils.quote(symbol+' NGX when:30d')}&hl=en-NG&gl=NG&ceid=NG:en"]
            if is_ngx:
                alt.append(f"https://businessday.ng/?s={requests.utils.quote(symbol)}&feed=rss2")
            for url in alt:
                raw.extend(self._fetch_feed(url))
                heads=normalize_headlines(raw,12)
                if heads: break
            print(f"  [NEWS] {symbol}: primary feeds empty, fallback headlines={len(heads)}")
        return heads
    def fetch_news_headlines(self, symbol: str, name: str, is_ngx: bool) -> str:
        items=self.fetch_news_items(symbol,name,is_ngx)
        if not items: return "No recent news headlines found."
        return "\n".join(f"- [{i['source']} {i['date'] or 'undated'}] {i['title']}" for i in items)

    def fetch_insider_preview(self, symbol, is_ngx):
        """Kobo Terminal insider-signal free preview (locked, 5 rows).
        Gross buys/sells/net from preview only; NGX PDF is truth."""
        if not is_ngx:
            return {"status":"not_applicable","note":"US insider filings are not in this feed; verify in SEC Form 4."}
        key=os.getenv("KOBO_TERMINAL_API_KEY")
        if not key:
            return {"status":"no_key","note":"KOBO_TERMINAL_API_KEY not set in pipeline env; verify director dealings in NGX disclosures."}
        try:
            r=requests.get("https://koboterminal.com/api/ngxdata/insider-signal",
              params={"symbol":ngx_canonical(symbol),"days":365,"limit":20},
              headers={"X-API-Key":key,"User-Agent":"EquityLens/0.3"},timeout=12,verify=True)
            if r.status_code!=200:
                return {"status":f"http_{r.status_code}","note":"Kobo insider preview unavailable this run; verify in NGX disclosures."}
            body=r.json(); rows=body.get("data") or []
            buys=[x for x in rows if str(x.get("transaction_type","")).lower()=="buy"]
            sells=[x for x in rows if str(x.get("transaction_type","")).lower()=="sell"]
            def tot(rs,f): return sum(float(x.get(f) or 0) for x in rs)
            latest=max(rows,key=lambda x:x.get("dealing_date") or "",default=None)
            return {"status":"preview","locked":bool(body.get("locked")),
              "preview_rows":len(rows),"total_available":body.get("total_available"),
              "gross_buy_shares":tot(buys,"volume"),"gross_sell_shares":tot(sells,"volume"),
              "net_shares":tot(buys,"volume")-tot(sells,"volume"),
              "gross_buy_value":tot(buys,"total_value"),"gross_sell_value":tot(sells,"total_value"),
              "net_value":tot(buys,"total_value")-tot(sells,"total_value"),
              "latest":({k:latest.get(k) for k in ("insider_name","role","transaction_type","volume","price","total_value","dealing_date","disclosure_created_at","pdf_url")} if latest else None),
              "rows":[{k:x.get(k) for k in ("insider_name","role","transaction_type","volume","price","total_value","dealing_date","pdf_url")} for x in rows[:5]],
              "note":"Free preview only (locked); gross/net cover preview rows, not full history. Confirm identity, route (open market/block/rights) and stake in the NGX PDF before scoring accumulation."}
        except Exception as e:
            return {"status":"error","note":f"Kobo insider preview failed ({type(e).__name__}); verify in NGX disclosures."}

    def calculate_technical_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate technical indicators in python."""
        if df is None or len(df)==0 or 'Close' not in df:
            return {k:0.0 for k in ('current_price','sma_20','sma_50','sma_200','macd','macd_signal','macd_hist','volatility','mc_prob_15pct_up','min_30d','max_30d')} | {'rsi':50.0}
        close = df['Close'].values
        
        # Calculate moving averages
        sma_20 = float(df['Close'].rolling(20).mean().iloc[-1]) if len(df) >= 20 else close[-1]
        sma_50 = float(df['Close'].rolling(50).mean().iloc[-1]) if len(df) >= 50 else close[-1]
        sma_200 = float(df['Close'].rolling(200).mean().iloc[-1]) if len(df) >= 200 else close[-1]
        
        # Calculate RSI (14)
        rsi = 50.0
        if len(df) >= 15:
            delta = df['Close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(14).mean()
            rs = gain / (loss + 1e-10)
            rsi = float(100 - (100 / (1 + rs)).iloc[-1])
            
        # Calculate MACD (12, 26, 9)
        macd_val, signal_val, hist_val = 0.0, 0.0, 0.0
        if len(df) >= 26:
            ema_12 = df['Close'].ewm(span=12, adjust=False).mean()
            ema_26 = df['Close'].ewm(span=26, adjust=False).mean()
            macd = ema_12 - ema_26
            signal = macd.ewm(span=9, adjust=False).mean()
            hist = macd - signal
            macd_val = float(macd.iloc[-1])
            signal_val = float(signal.iloc[-1])
            hist_val = float(hist.iloc[-1])
            
        # Volatility
        pct_change = df['Close'].pct_change(fill_method=None).dropna()
        hist_vol = float(pct_change.std() * np.sqrt(252) * 100) if len(pct_change) > 0 else 0.0
        
        # Monte Carlo Simulator (Fast python implementation)
        last_price = float(close[-1])
        mc_prob_up = 0.0
        target_up = last_price * 1.15  # 15% upside target
        
        if len(pct_change) > 5 and hist_vol > 0:
            drift = pct_change.mean() - 0.5 * pct_change.var()
            vol = pct_change.std()
            sim_paths = []
            for _ in range(200): # 200 runs
                rand = np.random.normal(0, 1, 30) # 30 days projection
                path = last_price * np.exp(np.cumsum(drift + vol * rand))
                sim_paths.append(path[-1])
            mc_prob_up = float(np.sum(np.array(sim_paths) >= target_up) / len(sim_paths) * 100)

        return {
            "current_price": last_price,
            "sma_20": sma_20,
            "sma_50": sma_50,
            "sma_200": sma_200,
            "rsi": rsi,
            "macd": macd_val,
            "macd_signal": signal_val,
            "macd_hist": hist_val,
            "volatility": hist_vol,
            "mc_prob_15pct_up": mc_prob_up,
            "min_30d": float(df['Close'].tail(30).min()) if len(df) >= 30 else float(df['Close'].min()),
            "max_30d": float(df['Close'].tail(30).max()) if len(df) >= 30 else float(df['Close'].max())
        }

    def fetch_fundamental_data(self, symbol: str, is_ngx: bool, snapshot=None) -> str:
        """Fetch fundamental data from yfinance (for US) or write sector benchmarks (for NGX)."""
        if is_ngx:
            if snapshot:
                return f"""Stock: {symbol} (Nigerian Exchange)
Consensus vendor snapshot (Kobo/Mansa one pipeline + NGN Market check):
- Price: NGN {_fmt_num(snapshot.get('price'))} (sources {_clean_text(snapshot.get('source_prices'))}, spread {_fmt_num(snapshot.get('price_spread_pct'),'%')}, confidence {_clean_text(snapshot.get('confidence'))})
- Change: {_fmt_num(snapshot.get('change_pct'),'%')} | 7d: {_fmt_num(snapshot.get('change_7d_pct'),'%')} | YTD: {_fmt_num(snapshot.get('change_ytd_pct'),'%')}
- Volume (conservative): {_fmt_num(snapshot.get('volume'))} | Value traded NGN: {_fmt_num(snapshot.get('value_traded'))}
- Market cap NGN: {_fmt_num(snapshot.get('market_cap'))} | Shares outstanding: {_fmt_num(snapshot.get('shares_outstanding'))}
- Sector: {_clean_text(snapshot.get('sector'))} | 52wk range: {_fmt_num(snapshot.get('low_52wk'))} - {_fmt_num(snapshot.get('high_52wk'))}
- Trade date: {_clean_text(snapshot.get('trade_date'))}
Earnings, dividend cover and book value are NOT in this feed: verify in NGX filings before any entry decision. Do not invent P/E or yield.
"""
            return f"""Stock: {symbol} (Nigerian Exchange - Lagos)
No NGX vendor consensus available this run (keys missing or vendors down).
Do not invent fundamentals. Label from price/liquidity evidence only and
state that NGX filings must be checked.
"""
        # For US, query yfinance
        try:
            import yfinance as yf
            from curl_cffi.requests import Session as CurlSession
            session = CurlSession(verify=True, impersonate="chrome")
            ticker = yf.Ticker(symbol, session=session)
            info = ticker.info
            
            # Select relevant metrics
            metrics = {
                "Long Name": info.get("longName", symbol),
                "Sector": info.get("sector", "N/A"),
                "Industry": info.get("industry", "N/A"),
                "Market Cap": info.get("marketCap", 0),
                "P/E Ratio (Trailing)": info.get("trailingPE", "N/A"),
                "P/E Ratio (Forward)": info.get("forwardPE", "N/A"),
                "PEG Ratio": info.get("pegRatio", "N/A"),
                "Price-to-Book (P/B)": info.get("priceToBook", "N/A"),
                "EV/EBITDA": info.get("enterpriseToEbitda", "N/A"),
                "Beta": info.get("beta", "N/A"),
                "Dividend Yield": info.get("dividendYield", 0) * 100 if info.get("dividendYield") else 0.0,
                "Profit Margin": info.get("profitMargins", 0) * 100 if info.get("profitMargins") else 0.0,
                "Operating Margin": info.get("operatingMargins", 0) * 100 if info.get("operatingMargins") else 0.0,
                "Revenue Growth (YoY)": info.get("revenueGrowth", 0) * 100 if info.get("revenueGrowth") else 0.0,
                "Total Debt/Equity": info.get("debtToEquity", "N/A"),
                "Quick Ratio": info.get("quickRatio", "N/A"),
                "Current Ratio": info.get("currentRatio", "N/A"),
                "Free Cash Flow": info.get("freeCashflow", "N/A")
            }
            
            lines = [f"{k}: {v}" for k, v in metrics.items()]
            return "\n".join(lines)
            
        except Exception as e:
            return f"Error fetching US fundamental data: {e}"


    def build_detail_tabs(self, symbol, name, df, is_ngx, snapshot, sector, tech, fundamental_summary, headlines, news_items=None, insider=None, enrichment=None):
        snap=snapshot or {}; tech=tech or {}
        def num(v):
            try:
                return float(v) if v is not None and pd.notna(v) else None
            except Exception:
                return None
        def ind(key, min_len):
            return num(tech.get(key)) if df is not None and len(df)>=min_len else None
        hist=[]; n=0 if df is None else len(df)
        if n and 'Close' in df:
            d=df.tail(180).copy()
            # Column names are sma20/sma50 (no underscore); access via .get guards.
            d['sma20']=d['Close'].rolling(20).mean(); d['sma50']=d['Close'].rolling(50).mean()
            for _,r in d.iterrows():
                hist.append({"date":str(r.get('Date'))[:10],"close":num(r.get('Close')),
                  "volume":num(r.get('Volume')),
                  "sma_20":num(r.get('sma20')),"sma_50":num(r.get('sma50'))})
        closes=[h['close'] for h in hist if h.get('close')]
        support=min(closes[-90:]) if closes else None; resistance=max(closes[-90:]) if closes else None
        cp=num(tech.get('current_price')) or (closes[-1] if closes else num(snap.get('price')))
        sma20=ind('sma_20',20)
        def ret(days):
            return round((closes[-1]/closes[-1-days]-1)*100,2) if len(closes)>days and closes[-1-days] else None
        def dist(v): return round((cp/v-1)*100,2) if cp and v else None
        vols=[h['volume'] for h in hist if h.get('volume')]
        atr=None
        if n>=15 and 'High' in df and 'Low' in df:
            tr=(df['High']-df['Low']).tail(14); atr=num(tr.mean())
        rsi_v=ind('rsi',15)
        ta_read=[]
        if sma20 and cp: ta_read.append(f"Price is {abs(dist(sma20))}% {'above' if cp>=sma20 else 'below'} SMA20")
        if rsi_v is not None: ta_read.append("RSI overbought zone (>70): chase risk" if rsi_v>70 else "RSI oversold zone (<30): falling-knife check" if rsi_v<30 else "RSI neutral (30-70)")
        if support and resistance and cp: ta_read.append(f"Range position: {round((cp-support)/(resistance-support)*100)}% of 90d support-resistance range" if resistance>support else "90d range is flat")
        technical={"history_days":n,"returns_pct":{"1d":ret(1),"7d":ret(7),"30d":ret(30),"90d":ret(90)},
          "distance_pct":{"sma_20":dist(sma20),"sma_50":dist(ind('sma_50',50)),"sma_200":dist(ind('sma_200',200)),"support_90d":dist(support),"resistance_90d":dist(resistance)},
          "atr_14":atr,"volume_latest":vols[-1] if vols else None,
          "volume_avg_20":round(sum(vols[-20:])/len(vols[-20:])) if vols else None,
          "drawdown_from_90d_high_pct":dist(resistance),"interpretation":ta_read,"series":hist,"current_price":cp,
          "sma_20":sma20,"sma_50":ind('sma_50',50),
          "sma_200":ind('sma_200',200),"rsi_14":ind('rsi',15),
          "macd":ind('macd',26),"macd_signal":ind('macd_signal',26),
          "macd_hist":ind('macd_hist',26),"volatility_pct":(num(tech.get('volatility')) if n>=15 else None),
          "support_90d":support,"resistance_90d":resistance,"low_30d":num(tech.get('min_30d')),"high_30d":num(tech.get('max_30d')),
          "trend":(("above SMA20" if cp>=sma20 else "below SMA20") if cp is not None and sma20 is not None else "insufficient history"),
          "consensus":{"confidence":snap.get('confidence'),"sources":snap.get('sources',[]),"source_prices":snap.get('source_prices'),"spread_pct":snap.get('price_spread_pct'),"trade_date":snap.get('trade_date')},
          "ml":{"status":"paper_validation_only","calibrated":False,"probability":None,
                "note":"No ML probability is shown until walk-forward calibration with fees, spreads, slippage and price limits is recorded in a paper diary."},
          "missing":[] if n>=50 else ["50+ sessions for SMA50/MACD reliability"] if n>=20 else ["20+ sessions for SMA20/RSI reliability"]}
        us={}
        if not is_ngx:
            for line in str(fundamental_summary or '').splitlines():
                if ': ' in line:
                    k,v=line.split(': ',1); us[k]=v
        enr=enrichment or {}; div=enr.get('dividends') or {}; disc=enr.get('disclosures') or {}; sec=enr.get('us_sec') or {}
        dps_ttm=div.get('dps_ttm'); div_yield=round(dps_ttm/cp*100,2) if dps_ttm and cp else None
        sec_eps=((sec.get('eps_diluted_annual') or {}).get('value'))
        sec_shares=((sec.get('shares_outstanding') or {}).get('value'))
        sec_equity=((sec.get('equity') or {}).get('value'))
        sec_bvps=(sec_equity/sec_shares) if sec_equity and sec_shares else None
        fundamental={"sector":sector or snap.get('sector'),"market_cap":snap.get('market_cap'),
          "shares_outstanding":snap.get('shares_outstanding'),"value_traded":snap.get('value_traded'),
          "volume":snap.get('volume'),"change_pct":snap.get('change_pct'),"change_7d_pct":snap.get('change_7d_pct'),
          "change_ytd_pct":snap.get('change_ytd_pct'),"change_1m_pct":snap.get('change_1m_pct'),"change_52w_pct":snap.get('change_52w_pct'),"low_52wk":snap.get('low_52wk'),"high_52wk":snap.get('high_52wk'),
          "valuation":{"pe":(round(cp/sec_eps,2) if cp and sec_eps and sec_eps>0 else us.get('P/E Ratio (Trailing)')),
            "pe_basis":("price / latest annual diluted EPS (SEC)" if sec_eps else "vendor snapshot"),
            "eps_diluted_annual":sec_eps,"forward_pe":us.get('P/E Ratio (Forward)'),
            "price_to_book":(round(cp/sec_bvps,2) if cp and sec_bvps else us.get('Price-to-Book (P/B)')),
            "book_value_per_share":round(sec_bvps,2) if sec_bvps else None,"ev_ebitda":us.get('EV/EBITDA'),
            "dps_ttm":dps_ttm,"dividend_yield_pct":div_yield if div_yield is not None else us.get('Dividend Yield'),"profit_margin_pct":us.get('Profit Margin'),
            "revenue_growth_pct":us.get('Revenue Growth (YoY)'),"debt_to_equity":us.get('Total Debt/Equity')},
          "dividends":div or None,"disclosures":disc or None,"sec_fundamentals":sec or None,
          "source":("NGX filings first; Kobo dividends + NGN disclosure links, vendor price/market cap" if is_ngx else "SEC EDGAR filing fundamentals; Yahoo history for price (personal-use data, verify)"),
          "missing":(["EPS/P/E","book value/P/B","dividend cover (needs EPS)","operating cash flow","debt & finance costs"] if is_ngx else ([] if sec else ["SEC fundamentals this run"])),
          "note":"Missing means not in feed, not zero. Do not invent valuation or yield; verify in latest filing/results." if is_ngx else "Snapshot ratios can be stale; verify in filings.",
          "derived":{"turnover_pct_of_market_cap":(round(snap['value_traded']/snap['market_cap']*100,3) if snap.get('value_traded') and snap.get('market_cap') else None),
            "position_in_52wk_pct":(round((cp-snap['low_52wk'])/(snap['high_52wk']-snap['low_52wk'])*100) if cp and snap.get('low_52wk') and snap.get('high_52wk') and snap['high_52wk']>snap['low_52wk'] else None),
            "liquidity_tier":("deep" if (snap.get('value_traded') or 0)>=500_000_000 else "adequate" if (snap.get('value_traded') or 0)>=50_000_000 else "thin - exit risk" if snap.get('value_traded') else "unknown")},
          "filing_checklist":(["capital adequacy","NPL ratio","cost-to-income","dividend cover","loan growth vs deposits"] if (sector or snap.get('sector'))=='Banks' else
            ["combined ratio / claims","premium growth","investment income quality","recapitalisation status","dividend cover"] if (sector or snap.get('sector'))=='Insurance' else
            ["revenue & EPS trend","operating cash flow","debt & finance costs","dividend history & cover","governance / related-party flags"]),
          "raw_summary":fundamental_summary}
        heads=normalize_headlines(news_items,12) if news_items else []
        if not heads:
            for line in str(headlines or '').splitlines():
                line=line.strip()
                if line.startswith('- ['):
                    heads.append({"source":line[3:].split(']')[0],"title":line.split('] ',1)[-1]})
        heads=normalize_headlines(heads,12)
        ytd=num(snap.get('change_ytd_pct')); ch52=num(snap.get('change_52w_pct')); rsi=num(tech.get('rsi'))
        crowd_ret=ytd if ytd is not None else ch52; crowd_label='YTD' if ytd is not None else '52-week'
        pos_w=("buy","accumulat","profit","growth","dividend","record","upgrade","expansion","approval","surge")
        neg_w=("sell","loss","decline","suspend","probe","fine","default","downgrade","warning","fall")
        tone=0
        for h in heads:
            t=(h.get('title') or '').lower()
            tone+=sum(w in t for w in pos_w)-sum(w in t for w in neg_w)
        fresh=[h for h in heads if h.get('age_days') is not None and h['age_days']<=21]
        ins=dict(insider or {"status":"not_checked","note":"Verify director dealings in NGX disclosures."})
        for _k in ("gross_buy_shares","gross_sell_shares","net_shares","gross_buy_value","gross_sell_value","net_value","preview_rows","total_available","latest","rows","locked"):
            ins.setdefault(_k, [] if _k=="rows" else False if _k=="locked" else None)
        ins.setdefault("note","Verify director dealings in NGX disclosures.")
        net=ins.get('net_shares') if isinstance(ins,dict) else None
        phase="insufficient evidence"
        if crowd_ret is not None:
            phase="popularity / crowding risk" if crowd_ret>100 and (rsi or 0)>65 else "recognition" if crowd_ret>30 else "quiet / neglect" if crowd_ret<0 else "early recognition"
            if net is not None and net<0 and crowd_ret>30: phase="distribution risk (preview net selling)"
            if net is not None and net>0 and crowd_ret<=30: phase="accumulation watch (preview net buying)"
        sentiment={"headlines":heads,"headline_count":len(heads),"fresh_headline_count":len(fresh),
          "latest_headline_date":max([h['date'] for h in heads if h.get('date')],default=None),
          "stale":bool(heads and not fresh),"stale_headline_count":sum(1 for h in heads if h.get("stale")),"undated_headline_count":sum(1 for h in heads if not h.get("date")),"tone_score":tone,
          "tone_note":"Transparent keyword tone only; read the article and filing, tone is not evidence.",
          "sources":sorted(set(h.get("source") for h in heads if h.get("source"))),"publishers":sorted(set(h.get("publisher") for h in heads if h.get("publisher"))),"source_mix":{src:sum(1 for h in heads if h.get("source")==src) for src in sorted(set(h.get("source") for h in heads if h.get("source")))},
          "crowd_phase":phase,"crowd_evidence":(f"{crowd_label} {crowd_ret}%, RSI {rsi:.1f}" if crowd_ret is not None and rsi is not None else f"{crowd_label} {crowd_ret}%" if crowd_ret is not None else "No YTD/52-week evidence in feed"),
          "insider":ins,
          "generated_at":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
          "note":"BusinessDay first for NGX, Google News second; dates shown, duplicates removed, stale flagged. Headlines are unverified sentiment context, NGX filings are truth."}
        return {"technical":technical,"fundamental":fundamental,"sentiment":sentiment}

    def run_stock_analysis(self, symbol: str, name: str, df: pd.DataFrame, is_ngx: bool, snapshot=None, use_llm: bool = True, sector: str = None, fallback_headlines=None, enrichment=None) -> Dict[str, Any]:
        """Run the full multi-agent pipeline on a stock."""
        print(f"\nAnalyzing stock: {symbol} - {name}...")
        
        # 1. Technical indicators
        tech_metrics = self.calculate_technical_metrics(df)
        tech_summary = f"""Current Price: {tech_metrics['current_price']:.2f}
20-day Simple Moving Average: {tech_metrics['sma_20']:.2f}
50-day Simple Moving Average: {tech_metrics['sma_50']:.2f}
200-day Simple Moving Average: {tech_metrics['sma_200']:.2f}
Relative Strength Index (RSI-14): {tech_metrics['rsi']:.2f} (placeholder 50 if fewer than 15 sessions; treat as unavailable)
MACD Line: {tech_metrics['macd']:.4f}
MACD Signal Line: {tech_metrics['macd_signal']:.4f}
MACD Histogram: {tech_metrics['macd_hist']:.4f}
Annualized Historical Volatility: {tech_metrics['volatility']:.2f}%
ML/Monte Carlo: uncalibrated simulation excluded; paper validation only, no probability claim.
30-day Low: {tech_metrics['min_30d']:.2f}
30-day High: {tech_metrics['max_30d']:.2f}
"""
        fundamental_summary = self.fetch_fundamental_data(symbol, is_ngx, snapshot)
        news_items = self.fetch_news_items(symbol, name, is_ngx)
        if not news_items and fallback_headlines:
            # Keep last-good dated headlines (stale-flagged by age) rather
            # than publishing sentiment with zero headlines.
            news_items = normalize_headlines(fallback_headlines,12)
            print(f"  [NEWS] {symbol}: fresh feeds empty; preserved {len(news_items)} last-good headlines")
        news_headlines = "\n".join(f"- [{i['source']} {i['date'] or 'undated'}] {i['title']}" for i in news_items) or 'No recent news headlines found.'
        insider = self.fetch_insider_preview(symbol, is_ngx)
        det = deterministic_assessment(tech_metrics, snapshot, is_ngx, len(df))
        # Deterministic evidence pack -> single LLM synthesis call.
        pipeline_context = f"""Stock: {symbol} ({name}), market: {'NGX' if is_ngx else 'US'}
## Deterministic technical metrics (computed in Python, trust these numbers)
{tech_summary}
## Fundamental data available
{fundamental_summary}
## Recent headlines (unverified sentiment only)
{news_headlines}
Deterministic research label (authoritative, use exactly this label and no other): {det['recommendation']}
Write the memo from this evidence only. Output only the memo, no reasoning or prompt text. Use Watch/Research deeper when price, liquidity and consensus data are present; reserve Insufficient data for genuinely missing evidence. Do not invent entry/target/stop prices.
"""
        if use_llm:
            print("  Running single synthesis call (deterministic metrics first)...")
            try:
                narrative_report = self.run(pipeline_context, temperature=0.2)
            except ProviderRateLimitError as e:
                print(f"  [RATE-LIMIT] {symbol}: deterministic memo fallback ({e})")
                narrative_report = ""
        else:
            print("  Deterministic memo (LLM budget reserved for top names).")
            narrative_report = ""
        
        # Robust metadata parse + deterministic fallback (free models
        # often return null/partial content; data present must not
        # collapse to all-Insufficient with 5/5/5 scores).
        json_meta = parse_metadata(narrative_report)
        # Deterministic label/scores are authoritative; LLM never overrides.
        rec = det["recommendation"]; overall = det["overall_rating"]
        scores = {k: det[k] for k in ("technical_score","fundamental_score","sentiment_score","risk_score")}
        clean_memo, memo_ok = sanitize_memo(narrative_report, rec)
        if memo_ok:
            narrative_report = clean_memo
        else:
            print(f"  [MEMO GUARD] {symbol}: leakage/misalignment/empty; deterministic fallback")
            narrative_report = deterministic_memo(symbol, rec, tech_metrics, snapshot,
                fundamental_summary, news_items,
                "Deterministic memo: LLM synthesis skipped, rate-limited, empty, leaked reasoning/prompt text, or contradicted the deterministic label.")
        if rec != "Entry zone":
            json_meta = {**json_meta, "entry_range":"N/A","target_1":"N/A","target_2":"N/A","stop_loss":"N/A"}
        # Plain-English data completeness: what is missing and why.
        _gaps=[]
        if len(df)<20: _gaps.append(f"Thin price history: {len(df)} session(s) stored, so SMA20/RSI/MACD are unavailable or unreliable. Daily snapshots now accumulate, so this fills over time.")
        elif len(df)<50: _gaps.append(f"Price history is {len(df)} sessions: SMA20/RSI usable, SMA50/MACD still thin.")
        if is_ngx: _gaps.append("Dividend history and filing links are in feed; EPS/P/E, book value, dividend cover, cash flow and debt still need the NGX filing itself (paid vendor ratios not used).")
        if not (snapshot or {}).get("confidence") and is_ngx: _gaps.append("No vendor consensus confidence this run: price is single-source or conflicted, recheck at close.")
        if not is_ngx: _gaps.append("US price is single-source Yahoo history (personal-use terms); fundamentals are SEC filing data. No second price witness yet.")
        if not news_items: _gaps.append("No fresh headlines this run: sentiment is insufficient evidence until a dated item or filing is checked.")
        # Create standard detail response
        return {
            "data_gaps": _gaps,
            "symbol": symbol,
            "name": name,
            "market": "NGX" if is_ngx else "US", "sector": sector,
            "price": tech_metrics["current_price"],
            "change_pct": float((snapshot or {}).get("change_pct") if (snapshot or {}).get("change_pct") is not None else (df['Change_Pct'].iloc[-1] if 'Change_Pct' in df.columns and len(df) > 0 else 0.0)),
            "confidence": (snapshot or {}).get("confidence"), "sources": (snapshot or {}).get("sources", []),
            "value_traded": (snapshot or {}).get("value_traded"), "market_cap": (snapshot or {}).get("market_cap"),
            "rsi": tech_metrics["rsi"] if len(df)>=15 else None,
            "volatility": tech_metrics["volatility"] if len(df)>=15 else None,
            "history_days": len(df),
            "recommendation": rec,
            "overall_rating": overall,
            "technical_score": scores["technical_score"],
            "fundamental_score": scores["fundamental_score"],
            "sentiment_score": scores["sentiment_score"],
            "risk_score": scores["risk_score"],
            "entry_range": json_meta.get("entry_range", "N/A"),
            "target_1": json_meta.get("target_1", "N/A"),
            "target_2": json_meta.get("target_2", "N/A"),
            "stop_loss": json_meta.get("stop_loss", "N/A"),
            "report_md": narrative_report,
            "price_history": df.tail(100)[['Date', 'Close', 'Volume']].to_dict('records'),
            **self.build_detail_tabs(symbol,name,df,is_ngx,snapshot,sector,tech_metrics,fundamental_summary,news_headlines,news_items,insider,enrichment)
        }
        
    def _write_status(self, output_folder, status, analysed, total, reason=""):
        try:
            os.makedirs(output_folder, exist_ok=True)
            with open(os.path.join(output_folder,"status.json"),"w",encoding="utf-8") as f:
                json.dump({"status":status,"analysed":analysed,"total":total,"reason":reason,
                           "generated_at":(now:=datetime.now(timezone.utc).isoformat().replace("+00:00","Z")),"synced_at":now,
                           "autonomy":"Scheduled GitHub Actions runs gather prices, BusinessDay/Google news and Kobo insider previews automatically; LLM synthesis once daily post-close, deterministic fallback otherwise; last-good data with stale banner if a run fails."},f,indent=2)
        except Exception as e: print(f"[WARNING] Could not write status.json: {e}")

    def batch_process(self, stocks_list: List[Dict[str, Any]], data_folder: str, output_folder: str, ngx_consensus=None, enrichment=None):
        """Batch process a list of stocks, generating JSON files for the dashboard."""
        os.makedirs(os.path.join(output_folder, "details"), exist_ok=True)
        
        summary_items = []
        auto_events = []
        try:
            llm_top = max(0, int(os.getenv("LLM_TOP_N", "12")))
        except ValueError:
            llm_top = 12
        # Autonomy quota guard: with several scheduled runs/day, LLM
        # synthesis runs once daily in the post-close window (>=14:00 UTC
        # = 15:00 WAT) unless LLM_FORCE=1. Other runs are deterministic:
        # fresh prices/news/insider still publish, memos use the clean
        # deterministic fallback, free-tier quotas survive unattended.
        _now=datetime.now(timezone.utc)
        if os.getenv("LLM_FORCE")!="1" and _now.hour<14:
            print(f"[LLM BUDGET] {_now:%H:%M} UTC pre-close run: deterministic memos, LLM reserved for post-close run")
            llm_top=0
        print(f"[LLM BUDGET] synthesis for top {llm_top} of {len(stocks_list)}; deterministic for the rest")
        for idx, stock in enumerate(stocks_list):
            symbol = stock['symbol']
            name = stock['name']
            is_ngx = stock['is_ngx']
            
            snapshot = (ngx_consensus or {}).get(ngx_canonical(symbol)) if is_ngx else None
            csv_path = os.path.join(data_folder, f"{symbol}.csv")
            if not os.path.exists(csv_path):
                # Legacy ticker filenames: FBNH is now FIRSTHOLDCO,
                # WAPCO is now HBMNG. Without this, renamed names got a
                # 1-session history while peers showed full TA.
                for alias in ({"FIRSTHOLDCO":"FBNH","HBMNG":"WAPCO"}.get(symbol),):
                    if alias and os.path.exists(os.path.join(data_folder,f"{alias}.csv")):
                        csv_path=os.path.join(data_folder,f"{alias}.csv")
                        print(f"  [HISTORY] {symbol}: using legacy {alias}.csv")
            prev_headlines=[]; prev_history=[]
            try:
                with open(os.path.join(output_folder,"details",f"{symbol}.json"),encoding="utf-8") as _f:
                    _prev=json.load(_f)
                    prev_headlines=(_prev.get("sentiment") or {}).get("headlines") or []
                    prev_history=_prev.get("price_history") or ((_prev.get("technical") or {}).get("series") or [])
            except Exception:
                prev_headlines=[]; prev_history=[]
            # Accumulated daily snapshots (restored from gh-pages each run):
            # this is how thin-history names build real history over time.
            snap_days={}
            try:
                with open(os.path.join(output_folder,"snapshots.json"),encoding="utf-8") as _f:
                    snap_days=(json.load(_f) or {}).get("days",{}) or {}
            except Exception:
                snap_days={}
            if not os.path.exists(csv_path) and not snapshot:
                print(f"[WARNING] No CSV or NGX consensus for {symbol}. Skipping.")
                continue

            try:
                if os.path.exists(csv_path):
                    df = pd.read_csv(csv_path)
                    df['Date'] = pd.to_datetime(df['Date'], format='mixed', dayfirst=True)
                else:
                    df = pd.DataFrame(columns=['Date','Open','High','Low','Close','Volume'])
                if snapshot:
                    # Append consensus close so NGX names analyse even when
                    # Yahoo/Investing history is missing (the old failure).
                    row = {'Date': pd.to_datetime(snapshot.get('trade_date') or datetime.now(timezone.utc).date()),
                           'Open': snapshot.get('open') or snapshot['price'],
                           'High': snapshot.get('high') or snapshot['price'],
                           'Low': snapshot.get('low') or snapshot['price'],
                           'Close': snapshot['price'], 'Volume': snapshot.get('volume') or 0}
                    df = pd.concat([df, pd.DataFrame([row])], ignore_index=True)
                    df = df.drop_duplicates(subset=['Date'], keep='last').sort_values('Date')
                # Merge accumulated history: snapshots + last-good detail
                # series, so expanded names are not stuck at 1 session.
                _extra=[]
                for _day,_row in snap_days.items():
                    _v=(_row or {}).get(symbol) if isinstance(_row,dict) else None
                    if isinstance(_v,dict) and _v.get('close'):
                        _extra.append({'Date':_day,'Open':_v['close'],'High':_v.get('high') or _v['close'],'Low':_v.get('low') or _v['close'],'Close':_v['close'],'Volume':_v.get('volume') or 0})
                for _h in prev_history:
                    _c=_h.get('close',_h.get('Close')); _d=_h.get('date',_h.get('Date'))
                    if _c and _d:
                        _extra.append({'Date':str(_d)[:10],'Open':_c,'High':_c,'Low':_c,'Close':_c,'Volume':_h.get('volume',_h.get('Volume')) or 0})
                if _extra:
                    df=pd.concat([df,pd.DataFrame(_extra)],ignore_index=True)
                    df['Date']=pd.to_datetime(df['Date'],format='mixed',dayfirst=True)
                    df=df.drop_duplicates(subset=['Date'],keep='last').sort_values('Date')
                for col in ('Open','High','Low','Close','Volume'):
                    if col not in df.columns: df[col] = df.get('Close', 0)
                    df[col] = pd.to_numeric(df[col], errors='coerce').ffill().fillna(0)

                enr={}
                if enrichment:
                    enr={"dividends":(enrichment.get("dividends") or {}).get(ngx_canonical(symbol)),
                         "disclosures":(enrichment.get("disclosures") or {}).get(ngx_canonical(symbol)),
                         "us_sec":(enrichment.get("us_sec") or {}).get(symbol)}
                if not is_ngx and len(df):
                    _sec=enr.get("us_sec") or {}; _shares=((_sec.get("shares_outstanding") or {}).get("value"))
                    _close=float(df['Close'].iloc[-1]); _vol=float(df['Volume'].iloc[-1]) if 'Volume' in df else None
                    _dates=pd.to_datetime(df['Date']); _yr=_dates.iloc[-1].year
                    _prior=df[_dates.dt.year<_yr]; _base=float(_prior['Close'].iloc[-1]) if len(_prior) else None
                    snapshot={"price":_close,"volume":_vol,"value_traded":(_close*_vol if _vol else None),
                      "market_cap":(_close*_shares if _shares else None),"shares_outstanding":_shares,
                      "change_ytd_pct":(round((_close/_base-1)*100,2) if _base else None),
                      "change_52w_pct":(round((_close/float(df['Close'].tail(252).iloc[0])-1)*100,2) if len(df)>20 else None),
                      "low_52wk":float(df['Close'].tail(252).min()),"high_52wk":float(df['Close'].tail(252).max()),
                      "confidence":"Single-source price + SEC filings","sources":["yahoo_history","sec_edgar"],
                      "source_prices":{"yahoo_history":_close},"trade_date":str(_dates.iloc[-1])[:10],
                      "sector":stock.get('sector')}
                # Run full analysis
                stock_result = self.run_stock_analysis(symbol, name, df, is_ngx, snapshot, use_llm=idx < llm_top, sector=stock.get('sector'), fallback_headlines=prev_headlines, enrichment=enr)
                
                # Write individual details json
                detail_filepath = os.path.join(output_folder, "details", f"{symbol}.json")
                
                # Format datetime to string for json serialization
                for item in stock_result['price_history']:
                    if isinstance(item['Date'], pd.Timestamp) or hasattr(item['Date'], 'isoformat'):
                        item['Date'] = item['Date'].isoformat()
                
                # Clean any float('nan') or float('inf') values before dumping to JSON
                cleaned_result = clean_nan(stock_result)
                        
                with open(detail_filepath, 'w', encoding='utf-8') as f:
                    json.dump(cleaned_result, f, indent=2, default=str)
                print(f"  [SAVED] {detail_filepath}")
                
                # Auto events: insider dealings + material fresh headlines,
                # generated every run so Events updates without Muse.
                _ins=(stock_result.get("sentiment") or {}).get("insider") or {}
                _lat=_ins.get("latest") or {}
                if _lat.get("dealing_date"):
                    auto_events.append({"date":str(_lat["dealing_date"])[:10],"tickers":symbol,
                      "title":f"Insider {str(_lat.get('transaction_type') or 'dealing').lower()}: {symbol}",
                      "body":f"{_lat.get('insider_name') or 'Insider'} ({_lat.get('role') or 'role n/a'}) {str(_lat.get('transaction_type') or '').lower()} {float(_lat.get('volume') or 0):,.0f} shares at {float(_lat.get('price') or 0):,.2f}. Kobo preview; verify in NGX disclosure PDF before acting.",
                      "source":"Kobo insider preview","auto":True})
                for _h in ((stock_result.get("sentiment") or {}).get("headlines") or []):
                    if (_h.get("age_days") is not None and _h["age_days"]<=7 and
                        any(k in _h["title"].lower() for k in ("dividend","results","profit","acqui","stake","rights issue","offer","suspend","appoint","resign","approval","listing"))):
                        auto_events.append({"date":_h.get("date") or "","tickers":symbol,
                          "title":_h["title"],"body":f"{_h.get('source') or 'News'} headline, unverified sentiment context. Verify in NGX filing/BusinessDay before acting.",
                          "source":_h.get("source"),"link":_h.get("link"),"auto":True})
                        break
                # Add to batch summary list
                summary_items.append({
                    "symbol": stock_result["symbol"],
                    "name": stock_result["name"],
                    "market": stock_result["market"], "sector": stock_result.get("sector"),
                    "price": stock_result["price"],
                    "change_pct": stock_result["change_pct"],
                    "rsi": stock_result["rsi"],
                    "volatility": stock_result["volatility"],
                    "recommendation": stock_result["recommendation"],
                    "overall_rating": stock_result["overall_rating"],
                    "technical_score": stock_result["technical_score"],
                    "fundamental_score": stock_result["fundamental_score"],
                    "sentiment_score": stock_result["sentiment_score"],
                    "risk_score": stock_result["risk_score"],
                    "entry_range": stock_result["entry_range"],
                    "target_1": stock_result["target_1"],
                    "target_2": stock_result["target_2"],
                    "stop_loss": stock_result["stop_loss"], "confidence": stock_result.get("confidence"),
                    "sources": stock_result.get("sources", []), "value_traded": stock_result.get("value_traded"),
                    "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
                    "market_cap": stock_result.get("market_cap"),
                    "headline_count": (stock_result.get("sentiment") or {}).get("headline_count",0),
                    "fresh_headline_count": (stock_result.get("sentiment") or {}).get("fresh_headline_count",0),
                    "latest_headline_date": (stock_result.get("sentiment") or {}).get("latest_headline_date"),
                    "crowd_phase": (stock_result.get("sentiment") or {}).get("crowd_phase"),
                    "history_days": stock_result.get("history_days"),
                    "data_gaps": stock_result.get("data_gaps", [])
                })
                
            except ProviderRateLimitError as e:
                print(f"[RATE-LIMIT] Aborting batch at {symbol}: {e}")
                if summary_items:
                    self._write_status(output_folder,"partial",len(summary_items),len(stocks_list),
                                       "LLM providers rate-limited mid-run; partial fresh results")
                    break
                self._write_status(output_folder,"stale",0,len(stocks_list),
                                   "LLM providers rate-limited (429/503); showing last good research data")
                raise
            except Exception as e:
                print(f"[ERROR] Failed processing {symbol}: {e}")
                import traceback
                traceback.print_exc()
                
        # Summary guard: never overwrite/deploy an empty or mock summary.
        # Raising here fails the pipeline step, so dashboard build/deploy
        # are skipped instead of silently publishing an empty dashboard.
        if not summary_items:
            self._write_status(output_folder,"stale",0,len(stocks_list),
                               "No fresh analysis this run; showing last good research data if available")
            raise RuntimeError(
                "No stocks analysed successfully; refusing to write empty summary.json "
                "(check LLM provider keys/models and data downloads above)")
        mock = [i["symbol"] for i in summary_items
                if "MOCK" in str(i.get("recommendation", "")).upper()]
        if mock:
            raise RuntimeError(f"Mock analysis detected for {mock}; refusing to write summary.json")
        print(f"[SUMMARY GUARD] {len(summary_items)}/{len(stocks_list)} stocks analysed")
        self._write_status(output_folder,"partial" if len(summary_items)<len(stocks_list) else "fresh",
                           len(summary_items),len(stocks_list),
                           "Some stocks could not be analysed this run" if len(summary_items)<len(stocks_list) else "")

        # Preserve last-good entries: a partial/failed run must never
        # shrink the dashboard (e.g. 15 stocks reverting to 2). Fresh
        # results replace their symbol; symbols not analysed this run
        # keep their previous summary entry and detail file.
        summary_filepath = os.path.join(output_folder, "summary.json")
        merged = {}
        try:
            with open(summary_filepath, encoding='utf-8') as f:
                for item in json.load(f):
                    if isinstance(item, dict) and item.get("symbol"):
                        merged[item["symbol"]] = item
        except Exception:
            merged = {}
        previous_count = len(merged)
        for item in summary_items:
            merged[item["symbol"]] = item
        # Keep requested universe order first, then any preserved extras.
        order = [s_["symbol"] for s_ in stocks_list]
        merged_items = [merged[sym] for sym in order if sym in merged]
        merged_items += [v for k, v in merged.items() if k not in order]
        if previous_count and len(merged_items) < previous_count:
            raise RuntimeError("Refusing to shrink last-good summary.json")
        print(f"[SUMMARY MERGE] fresh={len(summary_items)} "
              f"previous={previous_count} merged={len(merged_items)}")
        cleaned_summary = clean_nan(merged_items)
        tmp_filepath = summary_filepath + ".tmp"
        with open(tmp_filepath, 'w', encoding='utf-8') as f:
            json.dump(cleaned_summary, f, indent=2)
        os.replace(tmp_filepath, summary_filepath)
        print(f"\n[SUMMARY SAVED] {summary_filepath}")
        # Persist today's closes into snapshots.json so history builds
        # autonomously (restored from gh-pages at next run start).
        try:
            _spath=os.path.join(output_folder,"snapshots.json"); _snap={"days":{}}
            try:
                with open(_spath,encoding="utf-8") as _f: _snap=json.load(_f) or {"days":{}}
            except Exception: pass
            _today=datetime.now(timezone.utc).date().isoformat()
            _day=_snap.setdefault("days",{}).setdefault(_today,{})
            for _i in summary_items:
                if _i.get("price"):
                    _day[_i["symbol"]]={"close":_i["price"],"volume":None}
            # keep last 400 days
            _snap["days"]={k:_snap["days"][k] for k in sorted(_snap["days"])[-400:]}
            with open(_spath,"w",encoding="utf-8") as _f: json.dump(_snap,_f,indent=2)
            print(f"[SNAPSHOT] saved {_today} closes; {len(_snap['days'])} day(s) accumulated")
        except Exception as _e:
            print(f"[WARNING] snapshots.json not written: {_e}")
        # Publish auto events (newest first, deduped, capped).
        try:
            seen=set(); ev=[]
            for e in sorted(auto_events,key=lambda x:x.get("date") or "",reverse=True):
                k=(e["date"],e["tickers"],e["title"].lower()[:80])
                if k in seen: continue
                seen.add(k); ev.append(e)
            with open(os.path.join(output_folder,"events.json"),"w",encoding="utf-8") as f:
                json.dump({"generated_at":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),
                           "events":ev[:30]},f,indent=2)
            print(f"[EVENTS] published {len(ev[:30])} auto events")
        except Exception as e:
            print(f"[WARNING] events.json not written: {e}")
