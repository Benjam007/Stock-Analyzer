import os
import argparse
import sys
from typing import List, Dict, Any

# Ensure parent directory is in path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stock_downloader import StockDownloader, NGX_STOCKS, normalize_stock_symbol, get_stock_info
from src.agents.orchestrator import Orchestrator

# Default stocks list
DEFAULT_STOCKS = [
    # US Stocks
    {"symbol": "AAPL", "name": "Apple Inc.", "is_ngx": False},
    {"symbol": "MSFT", "name": "Microsoft Corp.", "is_ngx": False},
    {"symbol": "NVDA", "name": "NVIDIA Corp.", "is_ngx": False},
    {"symbol": "TSLA", "name": "Tesla Inc.", "is_ngx": False},
    {"symbol": "AMD", "name": "Advanced Micro Devices", "is_ngx": False},
    
    # Nigerian Stocks
    {"symbol": "DANGCEM", "name": "Dangote Cement Plc", "is_ngx": True},
    {"symbol": "ZENITHBANK", "name": "Zenith Bank Plc", "is_ngx": True},
    {"symbol": "GTCO", "name": "Guaranty Trust Holding Co", "is_ngx": True},
    {"symbol": "UBA", "name": "United Bank for Africa", "is_ngx": True},
    {"symbol": "FBNH", "name": "FBN Holdings Plc", "is_ngx": True},
    {"symbol": "ACCESSCORP", "name": "Access Holdings Plc", "is_ngx": True},
    {"symbol": "WAPCO", "name": "Lafarge Africa Plc", "is_ngx": True},
    {"symbol": "TRANSCORP", "name": "Transnational Corporation", "is_ngx": True},
    {"symbol": "FIDELITYBK", "name": "Fidelity Bank Plc", "is_ngx": True},
    {"symbol": "SEPLAT", "name": "Seplat Energy Plc", "is_ngx": True}
]

def parse_stocks_arg(stocks_str: str) -> List[Dict[str, Any]]:
    """Parse comma-separated stock list argument."""
    symbols = [s.strip().upper() for s in stocks_str.split(',') if s.strip()]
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
    
    # 2. Download stock data
    downloader = StockDownloader()
    symbols_to_download = [s['symbol'] for s in stocks_list]
    print(f"Downloading historical data...")
    downloader.download_multiple(symbols_to_download, days=args.days)
    
    # 3. Run multi-agent pipeline
    orchestrator = Orchestrator()
    orchestrator.batch_process(
        stocks_list=stocks_list,
        data_folder=args.data_folder,
        output_folder=args.output_folder
    )
    
    print("\nPipeline execution complete!")

if __name__ == "__main__":
    main()
