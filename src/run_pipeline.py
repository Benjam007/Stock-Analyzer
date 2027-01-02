import os
import argparse
import sys
import json
import urllib.request
from typing import List, Dict, Any

# Ensure parent directory is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stock_downloader import StockDownloader, NGX_STOCKS, normalize_stock_symbol, get_stock_info
from src.agents.orchestrator import Orchestrator
from src.research.data_sources import fetch_ngx_consensus, canonical as ngx_canonical
from src.research.funds import write_funds
from src.research.enrichment import get_enrichment

# Default stocks list
# Diversified general watchlist. Order = LLM priority: deterministic
# analysis covers every name; LLM synthesis is spent on the top
# LLM_TOP_N (default 12) so free-tier budget survives expansion.
DEFAULT_STOCKS = [
    # NGX core / LLM priority
    {"symbol": "ZENITHBANK", "name": "Zenith Bank Plc", "is_ngx": True, "sector": "Banks"},
    {"symbol": "GTCO", "name": "Guaranty Trust Holding Co", "is_ngx": True, "sector": "Banks"},
    {"symbol": "MTNN", "name": "MTN Nigeria Communications Plc", "is_ngx": True, "sector": "Telecoms"},
    {"symbol": "DANGCEM", "name": "Dangote Cement Plc", "is_ngx": True, "sector": "Cement & industrials"},
    {"symbol": "BUACEMENT", "name": "BUA Cement Plc", "is_ngx": True, "sector": "Cement & industrials"},
    {"symbol": "SEPLAT", "name": "Seplat Energy Plc", "is_ngx": True, "sector": "Energy"},
    {"symbol": "UBA", "name": "United Bank for Africa", "is_ngx": True, "sector": "Banks"},
    {"symbol": "FIRSTHOLDCO", "name": "First HoldCo Plc", "is_ngx": True, "sector": "Banks"},
    {"symbol": "ACCESSCORP", "name": "Access Holdings Plc", "is_ngx": True, "sector": "Banks"},
    {"symbol": "BUAFOODS", "name": "BUA Foods Plc", "is_ngx": True, "sector": "Consumer & food"},
    {"symbol": "DANGREF", "name": "Dangote Petroleum Refinery & Petrochemicals", "is_ngx": True, "sector": "Energy"},
    {"symbol": "NGXGROUP", "name": "Nigerian Exchange Group Plc", "is_ngx": True, "sector": "Market infrastructure"},
    # NGX diversified tail: deterministic-first
    {"symbol": "HBMNG", "name": "HBM Nigeria Plc", "is_ngx": True, "sector": "Cement & industrials"},
    {"symbol": "DANGSUGAR", "name": "Dangote Sugar Refinery Plc", "is_ngx": True, "sector": "Consumer & food"},
    {"symbol": "NASCON", "name": "NASCON Allied Industries Plc", "is_ngx": True, "sector": "Consumer & food"},
    {"symbol": "AIRTELAFRI", "name": "Airtel Africa Plc", "is_ngx": True, "sector": "Telecoms"},
    {"symbol": "FIDELITYBK", "name": "Fidelity Bank Plc", "is_ngx": True, "sector": "Banks"},
    {"symbol": "STANBIC", "name": "Stanbic IBTC Holdings Plc", "is_ngx": True, "sector": "Banks"},
    {"symbol": "FCMB", "name": "FCMB Group Plc", "is_ngx": True, "sector": "Banks"},
    {"symbol": "TRANSCORP", "name": "Transnational Corporation Plc", "is_ngx": True, "sector": "Energy & conglomerate"},
    {"symbol": "ARADEL", "name": "Aradel Holdings Plc", "is_ngx": True, "sector": "Energy"},
    {"symbol": "OANDO", "name": "Oando Plc", "is_ngx": True, "sector": "Energy"},
    {"symbol": "NESTLE", "name": "Nestle Nigeria Plc", "is_ngx": True, "sector": "Consumer & food"},
    {"symbol": "NB", "name": "Nigerian Breweries Plc", "is_ngx": True, "sector": "Consumer & food"},
    {"symbol": "GUINNESS", "name": "Guinness Nigeria Plc", "is_ngx": True, "sector": "Consumer & food"},
    {"symbol": "UNILEVER", "name": "Unilever Nigeria Plc", "is_ngx": True, "sector": "Consumer & food"},
    {"symbol": "PZ", "name": "PZ Cussons Nigeria Plc", "is_ngx": True, "sector": "Consumer & food"},
    {"symbol": "PRESCO", "name": "Presco Plc", "is_ngx": True, "sector": "Agriculture"},
    {"symbol": "OKOMUOIL", "name": "Okomu Oil Palm Plc", "is_ngx": True, "sector": "Agriculture"},
    {"symbol": "INTENEGINS", "name": "International Energy Insurance Plc", "is_ngx": True, "sector": "Insurance"},
    {"symbol": "AIICO", "name": "AIICO Insurance Plc", "is_ngx": True, "sector": "Insurance"},
    {"symbol": "MANSARD", "name": "AXA Mansard Insurance Plc", "is_ngx": True, "sector": "Insurance"},
    {"symbol": "NEM", "name": "NEM Insurance Plc", "is_ngx": True, "sector": "Insurance"},
    {"symbol": "ZICHIS", "name": "Zichis Agro Allied Industries Plc", "is_ngx": True, "sector": "Agriculture"},
    # US future lane: deterministic tail until NGX desk is proven
    {"symbol": "AAPL", "name": "Apple Inc.", "is_ngx": False, "sector": "US tech"},
    {"symbol": "MSFT", "name": "Microsoft Corp.", "is_ngx": False, "sector": "US tech"},
    {"symbol": "NVDA", "name": "NVIDIA Corp.", "is_ngx": False, "sector": "US tech"},
    {"symbol": "TSLA", "name": "Tesla Inc.", "is_ngx": False, "sector": "US tech"},
    {"symbol": "AMD", "name": "Advanced Micro Devices", "is_ngx": False, "sector": "US tech"},
]

LAST_GOOD_SUMMARY_URL = (
    "https://raw.githubusercontent.com/Benjam007/Stock-Analyzer/"
    "gh-pages/data/summary.json"
)
LAST_GOOD_SNAPSHOTS_URL = (
    "https://raw.githubusercontent.com/Benjam007/Stock-Analyzer/"
    "gh-pages/data/snapshots.json"
)

def restore_last_good_summary(output_folder):
    """Seed local summary from deployed gh-pages if it is larger.

    A failed/partial run must never shrink the live dashboard back to the
    small committed seed. Restoring at pipeline start means even a later
    crash deploys the last-good rows; orchestrator merge then preserves
    any symbols not refreshed this run.
    """
    path = os.path.join(output_folder, "summary.json")
    local = []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, list):
                local = [i for i in data if isinstance(i, dict) and i.get("symbol")]
    except Exception:
        local = []
    try:
        req = urllib.request.Request(
            LAST_GOOD_SUMMARY_URL,
            headers={"User-Agent": "EquityLens/1.0 (+last-good restore)"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            remote = json.load(resp)
    except Exception as e:
        print(f"[LAST-GOOD] restore skipped ({e}); local rows={len(local)}")
        return len(local)
    if not isinstance(remote, list):
        print(f"[LAST-GOOD] restore skipped (remote not a list); local rows={len(local)}")
        return len(local)
    remote = [i for i in remote if isinstance(i, dict) and i.get("symbol")]
    if len(remote) <= len(local):
        print(f"[LAST-GOOD] local rows={len(local)} remote rows={len(remote)}; keeping local")
        return len(local)
    os.makedirs(output_folder, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(remote, f, indent=2)
    os.replace(tmp, path)
    print(f"[LAST-GOOD] restored {len(remote)} rows from gh-pages (local had {len(local)})")
    return len(remote)


def restore_daily_snapshots(output_folder):
    """Restore accumulated snapshots.json from gh-pages if it has more days."""
    path=os.path.join(output_folder,"snapshots.json"); local_days=0
    try:
        with open(path,encoding="utf-8") as f: local_days=len((json.load(f) or {}).get("days",{}))
    except Exception: local_days=0
    try:
        req=urllib.request.Request(LAST_GOOD_SNAPSHOTS_URL,headers={"User-Agent":"EquityLens/1.0 (+snapshot restore)"})
        with urllib.request.urlopen(req,timeout=20) as resp: remote=json.load(resp)
    except Exception as e:
        print(f"[SNAPSHOT] restore skipped ({e}); local days={local_days}"); return local_days
    remote_days=len((remote or {}).get("days",{})) if isinstance(remote,dict) else 0
    if remote_days<=local_days:
        print(f"[SNAPSHOT] local days={local_days} remote days={remote_days}; keeping local"); return local_days
    os.makedirs(output_folder,exist_ok=True); tmp=path+".tmp"
    with open(tmp,"w",encoding="utf-8") as f: json.dump(remote,f,indent=2)
    os.replace(tmp,path); print(f"[SNAPSHOT] restored {remote_days} day(s) from gh-pages")
    return remote_days


def restore_last_good_details(output_folder, stocks_list):
    """Seed details/ from gh-pages so a run with blocked news feeds can
    preserve last-good dated headlines instead of publishing zero.
    Fresh analysis overwrites each symbol it processes."""
    details_dir=os.path.join(output_folder,"details"); os.makedirs(details_dir,exist_ok=True)
    restored=0
    for stock in stocks_list:
        sym=stock["symbol"]; path=os.path.join(details_dir,f"{sym}.json")
        try:
            with open(path,encoding="utf-8") as f:
                if (json.load(f).get("sentiment") or {}).get("headlines"):
                    continue
        except Exception:
            pass
        try:
            req=urllib.request.Request(
                f"https://raw.githubusercontent.com/Benjam007/Stock-Analyzer/gh-pages/data/details/{sym}.json",
                headers={"User-Agent":"EquityLens/1.0 (+last-good details restore)"})
            with urllib.request.urlopen(req,timeout=15) as resp:
                remote=json.load(resp)
            if isinstance(remote,dict) and remote.get("symbol")==sym:
                with open(path,"w",encoding="utf-8") as f: json.dump(remote,f,indent=2)
                restored+=1
        except Exception:
            continue
    print(f"[LAST-GOOD] restored {restored} detail file(s) for headline fallback")
    return restored


def parse_stocks_arg(stocks_str: str) -> List[Dict[str, Any]]:
    """Parse comma-separated stock list argument."""
    symbols = [ngx_canonical(s) for s in stocks_str.split(',') if s.strip()]
    stocks_list = []
    
    for sym in symbols:
        stock_info = get_stock_info(sym)
        if stock_info:
            stocks_list.append({
                "symbol": sym,
                "name": stock_info[0],
                "is_ngx": True
            })
        else:
            # Assume US stock if not in NGX database
            stocks_list.append({
                "symbol": sym,
                "name": f"{sym} Stock",
                "is_ngx": False
            })
            
    return stocks_list

def load_env():
    """Load environment variables from .env file in the project root."""
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    env_path = os.path.join(root_dir, ".env")
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    os.environ[key.strip()] = val.strip()

def main():
    load_env()
    parser = argparse.ArgumentParser(description="Run the multi-agent stock analysis pipeline.")
    
    parser.add_argument(
        "--stocks",
        type=str,
        help="Comma-separated stock symbols to analyze (e.g. AAPL,DANGCEM)"
    )
    
    parser.add_argument(
        "--all",
        action="store_true",
        help="Analyze all default US and NGX stocks"
    )
    
    parser.add_argument(
        "--days",
        type=int,
        default=730,
        help="Number of days of history to download (default: 730)"
    )
    
    parser.add_argument(
        "--data-folder",
        type=str,
        default="stock_data",
        help="Folder to store downloaded CSVs (default: stock_data)"
    )
    
    parser.add_argument(
        "--output-folder",
        type=str,
        default="dashboard/public/data",
        help="Folder to save JSON output reports (default: dashboard/public/data)"
    )
    
    args = parser.parse_args()
    
    # 1. Determine stock list
    if args.all:
        stocks_list = DEFAULT_STOCKS
    elif args.stocks:
        stocks_list = parse_stocks_arg(args.stocks)
    else:
        print("Error: You must specify --stocks or --all to run the pipeline.")
        sys.exit(1)
        
    print(f"Starting pipeline for {len(stocks_list)} stocks...")
    restore_last_good_summary(args.output_folder)
    restore_daily_snapshots(args.output_folder)
    restore_last_good_details(args.output_folder, stocks_list)
    
    # 2. Data: NGX from Kobo/Mansa + NGN Market consensus (env secrets);
    # Yahoo/Investing only for US history. NGX scraping is retired.
    ngx_symbols = [s['symbol'] for s in stocks_list if s['is_ngx']]
    ngx_consensus = fetch_ngx_consensus(ngx_symbols) if ngx_symbols else {}
    us_symbols = [s['symbol'] for s in stocks_list if not s['is_ngx']]
    if us_symbols:
        downloader = StockDownloader()
        print("Downloading US historical data...")
        downloader.download_multiple(us_symbols, days=args.days)
    if ngx_symbols and not ngx_consensus:
        print("[NGX-DATA] WARNING: no consensus data. Add GitHub secrets "
              "KOBO_TERMINAL_API_KEY, MANSA_API_KEY, NGN_MARKET_API_KEY "
              "(see docs/DATA_SOURCES.md). Falling back to any legacy CSVs.")
    
    # 3. Run multi-agent pipeline
    orchestrator = Orchestrator()
    enrichment = get_enrichment(args.output_folder, ngx_symbols, us_symbols)
    orchestrator.batch_process(
        stocks_list=stocks_list,
        data_folder=args.data_folder,
        output_folder=args.output_folder,
        ngx_consensus=ngx_consensus,
        enrichment=enrichment
    )
    
    write_funds(args.output_folder)
    print("\nPipeline execution complete!")

if __name__ == "__main__":
    main()
