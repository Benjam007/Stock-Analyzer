"""
================================================================================
STOCK DATA DOWNLOADER FOR INVESTING.COM
================================================================================
Downloads historical stock price data from investing.com
Specifically designed for Nigerian Stock Exchange (NGX) stocks

Usage:
    python stock_downloader.py                    # Interactive mode
    python stock_downloader.py --stock DANGCEM    # Download specific stock
    python stock_downloader.py --list             # Show available NGX stocks

Author: For Nigerian Penny Stock Analysis
================================================================================
"""

import os
import sys
import time
import random
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

# Try to import required packages
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    print("ERROR: 'requests' package not installed.")
    print("Run: pip install requests")

try:
    from bs4 import BeautifulSoup
    BS4_AVAILABLE = True
except ImportError:
    BS4_AVAILABLE = False
    print("ERROR: 'beautifulsoup4' package not installed.")
    print("Run: pip install beautifulsoup4")

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    print("ERROR: 'pandas' package not installed.")
    print("Run: pip install pandas")

# Check if all required packages are available
if not all([REQUESTS_AVAILABLE, BS4_AVAILABLE, PANDAS_AVAILABLE]):
    print("\nPlease install missing packages and try again.")
    print("Run: pip install requests beautifulsoup4 pandas")
    sys.exit(1)

# Optional: Try to import yfinance as fallback
try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False


# =============================================================================
# CONFIGURATION
# =============================================================================

class Config:
    """Configuration settings"""
    
    # Output folder
    DATA_FOLDER = 'stock_data'
    
    # Date range (default: last 2 years)
    DEFAULT_DAYS = 730  # 2 years
    
    # Request settings
    REQUEST_TIMEOUT = 30
    RETRY_ATTEMPTS = 3
    DELAY_BETWEEN_REQUESTS = 2  # seconds
    
    # User agent to mimic browser
    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    ]


# Create data folder if not exists
os.makedirs(Config.DATA_FOLDER, exist_ok=True)


# =============================================================================
# NIGERIAN STOCK EXCHANGE (NGX) STOCK DATABASE
# =============================================================================

# Dictionary of popular Nigerian stocks with their investing.com URLs
# Format: 'SYMBOL': ('Full Name', 'investing.com URL path')

NGX_STOCKS = {
    # === BANKING ===
    'ACCESSCORP': ('Access Holdings Plc', 'access-holdings-plc'),
    'GTCO': ('Guaranty Trust Holding Co', 'guaranty-bnk'),
    'ZENITHBANK': ('Zenith Bank Plc', 'zenithbank'),
    'UBA': ('United Bank for Africa', 'uba'),
    'FBNH': ('FBN Holdings Plc', 'fbn-holdings'),
    'STANBIC': ('Stanbic IBTC Holdings', 'stanbic-ibtc-holdings'),
    'FIDELITYBK': ('Fidelity Bank Plc', 'fidelitybk'),
    'FCMB': ('FCMB Group Plc', 'firstcity-bnk'),
    'STERLINGNG': ('Sterling Financial Holdings', 'sterling-bank'),
    'WEMABANK': ('Wema Bank Plc', 'wema-bank'),
    'UNIONBANK': ('Union Bank of Nigeria', 'union-bank-of-nigeria'),
    'UNITYBNK': ('Unity Bank Plc', 'unity-bank'),
    
    # === OIL & GAS ===
    'SEPLAT': ('Seplat Energy Plc', 'seplat-petroleum-development'),
    'OANDO': ('Oando Plc', 'oando'),
    'TOTALENERGIES': ('TotalEnergies Marketing Nigeria', 'total-nigeria'),
    'CONOIL': ('Conoil Plc', 'conoil'),
    'EABORIG': ('Eterna Plc', 'eterna-oil'),
    'JAPAULGOLD': ('Japaul Gold and Ventures', 'japaul-gold-and-ventures'),
    'MRS': ('MRS Oil Nigeria Plc', 'mrs-oil-nigeria'),
    
    # === CEMENT / BUILDING MATERIALS ===
    'DANGCEM': ('Dangote Cement Plc', 'dangcem'),
    'BUACEMENT': ('BUA Cement Plc', 'bua-cement'),
    'WAPCO': ('Lafarge Africa Plc', 'wapco'),
    
    # === CONSUMER GOODS ===
    'NESTLE': ('Nestle Nigeria Plc', 'nestle-nigeria'),
    'DANGSUGAR': ('Dangote Sugar Refinery', 'dangote-sugar'),
    'FLOURMILL': ('Flour Mills of Nigeria', 'flour-mills-of-nigeria'),
    'BUAFOODS': ('BUA Foods Plc', 'bua-foods'),
    'NASCON': ('NASCON Allied Industries', 'nascon-allied-industries'),
    'CADBURY': ('Cadbury Nigeria Plc', 'cadbury-nigeria'),
    'UNILEVER': ('Unilever Nigeria Plc', 'unilever-nigeria'),
    'NB': ('Nigerian Breweries Plc', 'nigerian-breweries'),
    'GUINNESS': ('Guinness Nigeria Plc', 'guinness-nigeria'),
    'INTBREW': ('International Breweries', 'international-breweries'),
    'CHAMPION': ('Champion Breweries Plc', 'champion-breweries'),
    'HONYFLOUR': ('Honeywell Flour Mills', 'honeywell-flour-mills'),
    'VITAFOAM': ('Vitafoam Nigeria Plc', 'vitafoam-nigeria'),
    
    # === TELECOMMUNICATIONS ===
    'MTNN': ('MTN Nigeria Communications', 'mtn-nigeria'),
    'AIRTELAFRI': ('Airtel Africa Plc', 'airtel-africa'),
    
    # === INSURANCE ===
    'AIICO': ('AIICO Insurance Plc', 'aiico-insurance'),
    'MANSARD': ('AXA Mansard Insurance', 'axa-mansard-insurance'),
    'CORNERST': ('Cornerstone Insurance', 'cornerstone-insurance'),
    'CUSTODIAN': ('Custodian Investment Plc', 'custodian-allied-insurance'),
    'LASACO': ('Lasaco Assurance Plc', 'lasaco-assurance'),
    'LINKASSURE': ('Linkage Assurance Plc', 'linkage-assurance'),
    'MBENEFIT': ('Mutual Benefits Assurance', 'mutual-benefits-assurance'),
    'NEM': ('NEM Insurance Plc', 'nem-insurance'),
    'NIGERINS': ('Niger Insurance Plc', 'niger-insurance'),
    'PRESTIGE': ('Prestige Assurance Plc', 'prestige-assurance'),
    'REGALINS': ('Regency Assurance Plc', 'regency-alliance-insurance'),
    'ROYALEX': ('Royal Exchange Plc', 'royal-exchange'),
    'SOVRENINS': ('Sovereign Trust Insurance', 'sovereign-trust-insurance'),
    'VERITASKAP': ('Veritas Kapital Assurance', 'veritas-kapital-assurance'),
    'WAPIC': ('Wapic Insurance Plc', 'wapic-insurance'),
    'CHIPLC': ('Consolidated Hallmark Insurance', 'consolidated-hallmark'),
    'INTENEGINS': ('International Energy Insurance', 'international-energy-insurance'),
    
    # === INDUSTRIAL / MANUFACTURING ===
    'DANGOTE': ('Dangote Industries', 'dangote'),
    'TRANSCORP': ('Transnational Corporation', 'transcorp'),
    'BUAFOODS': ('BUA Foods Plc', 'bua-foods'),
    'CUTIX': ('Cutix Plc', 'cutix'),
    'BERGER': ('Berger Paints Nigeria', 'berger-paints-nigeria'),
    'CAPHOTEL': ('Capital Hotel Plc', 'capital-hotel'),
    'CAVERTON': ('Caverton Offshore Support', 'caverton-offshore-support'),
    'CHAMS': ('Chams Holding Company', 'chams'),
    
    # === REAL ESTATE / PROPERTY ===
    'UPDC': ('UPDC Plc', 'updc'),
    'UPDCREIT': ('UPDC Real Estate Investment Trust', 'updc-reit'),
    
    # === AGRICULTURE ===
    'OKOMUOIL': ('Okomu Oil Palm Plc', 'okomu-oil-palm'),
    'PRESCO': ('Presco Plc', 'presco'),
    'LIVESTOCK': ('Livestock Feeds Plc', 'livestock-feeds'),
    'ELLAHLAKES': ('Ellah Lakes Plc', 'ellah-lakes'),
    
    # === HEALTHCARE / PHARMACEUTICALS ===
    'FIDSON': ('Fidson Healthcare Plc', 'fidson-healthcare'),
    'GLAXOSMITH': ('GlaxoSmithKline Nigeria', 'glaxosmithkline-nigeria'),
    'MAYBAKER': ('May and Baker Nigeria', 'may-and-baker-nigeria'),
    'NEIMETH': ('Neimeth International', 'neimeth-international'),
    'PHARMDEKO': ('Pharma-Deko Plc', 'pharma-deko'),
    
    # === CONGLOMERATES ===
    'JOHNHOLT': ('John Holt Plc', 'john-holt'),
    'PZ': ('PZ Cussons Nigeria Plc', 'pz-cussons-nigeria'),
    'UACN': ('UAC of Nigeria Plc', 'uac-of-nigeria'),
    'SCOA': ('SCOA Nigeria Plc', 'scoa-nigeria'),
    
    # === TECHNOLOGY / SERVICES ===
    'COURTVILLE': ('Courteville Business Solutions', 'courtville-business-solutions'),
    'CWG': ('CWG Plc', 'cwg'),
    'ETRANZACT': ('eTranzact International', 'etranzact-international'),
    
    # === PENNY STOCKS (Low-priced stocks) ===
    'AUSTINLAZ': ('Austin Laz and Company', 'austin-laz'),
    'ABCTRANS': ('ABC Transport Plc', 'abc-transport'),
    'ACADEMY': ('Academy Press Plc', 'academy-press'),
    'AFRINSURE': ('African Alliance Insurance', 'african-alliance-insurance'),
    'AFRIPRUD': ('Africa Prudential Plc', 'africa-prudential'),
    'ALEX': ('Alexis Resources', 'alexis-resources'),
    'DEAPCAP': ('DEAP Capital Management', 'deap-capital'),
    'EKOCORP': ('Ekocorp Plc', 'ekocorp'),
    'GOLDINSURE': ('Goldlink Insurance', 'goldlink-insurance'),
    'GUINEAINS': ('Guinea Insurance Plc', 'guinea-insurance'),
    'LEARNAFRCA': ('Learn Africa Plc', 'learn-africa'),
    'MORISON': ('Morison Industries', 'morison-industries'),
    'MULTIVERSE': ('Multiverse Mining and Exploration', 'multiverse-mining'),
    'RTBRISCOE': ('R T Briscoe Plc', 'rt-briscoe'),
    'REDSTAREX': ('Red Star Express Plc', 'red-star-express'),
    'TANTALIZER': ('Tantalizers Plc', 'tantalizers'),
    'THOMASWY': ('Thomas Wyatt Nigeria', 'thomas-wyatt'),
    'TRIPPLEG': ('Tripple Gee and Company', 'tripple-gee'),
    'ABORSUGAR': ('A.G. Leventis Nigeria', 'ag-leventis'),
}

# Additional mapping for common alternative names
STOCK_ALIASES = {
    'JAPAUL': 'JAPAULGOLD',
    'ACCESS': 'ACCESSCORP',
    'GTB': 'GTCO',
    'ZENITH': 'ZENITHBANK',
    'FIDELITY': 'FIDELITYBK',
    'STERLING': 'STERLINGNG',
    'TOTAL': 'TOTALENERGIES',
    'LAFARGE': 'WAPCO',
    'MTN': 'MTNN',
    'AIRTEL': 'AIRTELAFRI',
    'DANGOTECEMENT': 'DANGCEM',
    'BUA': 'BUACEMENT',
    'VERITASKAPITAL': 'VERITASKAP',
    'INTENERGY': 'INTENEGINS',
}


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def get_random_user_agent() -> str:
    """Get a random user agent string"""
    return random.choice(Config.USER_AGENTS)


def get_headers() -> Dict[str, str]:
    """Get request headers that mimic a browser"""
    return {
        'User-Agent': get_random_user_agent(),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0',
    }


def normalize_stock_symbol(symbol: str) -> str:
    """Normalize stock symbol and resolve aliases"""
    symbol = symbol.upper().strip()
    
    # Check aliases
    if symbol in STOCK_ALIASES:
        symbol = STOCK_ALIASES[symbol]
    
    return symbol


def get_stock_info(symbol: str) -> Optional[Tuple[str, str]]:
    """Get stock name and URL path from symbol"""
    symbol = normalize_stock_symbol(symbol)
    
    if symbol in NGX_STOCKS:
        return NGX_STOCKS[symbol]
    
    return None


def clean_numeric_value(value: str) -> float:
    """Clean and convert a string to numeric value"""
    if not value or value == '-' or value == 'N/A':
        return float('nan')
    
    # Remove commas and whitespace
    value = value.strip().replace(',', '')
    
    # Handle percentages
    if '%' in value:
        value = value.replace('%', '')
    
    # Handle volume suffixes
    multiplier = 1
    if value.endswith('K'):
        multiplier = 1000
        value = value[:-1]
    elif value.endswith('M'):
        multiplier = 1000000
        value = value[:-1]
    elif value.endswith('B'):
        multiplier = 1000000000
        value = value[:-1]
    
    try:
        return float(value) * multiplier
    except ValueError:
        return float('nan')


def format_date_for_investing(date: datetime) -> str:
    """Format date for investing.com URL"""
    return date.strftime('%m/%d/%Y')


# =============================================================================
# INVESTING.COM DOWNLOADER
# =============================================================================

class InvestingComDownloader:
    """
    Downloads historical stock data from investing.com
    """
    
    BASE_URL = "https://www.investing.com"
    
    def __init__(self):
        from curl_cffi.requests import Session as CurlSession
        self.session = CurlSession(verify=False, impersonate="chrome")
        self.session.headers.update(get_headers())
    
    def download_stock(self, symbol: str, days: int = None) -> Optional[pd.DataFrame]:
        """
        Download historical data for a stock.
        
        Args:
            symbol: Stock symbol (e.g., 'DANGCEM', 'JAPAUL')
            days: Number of days of history (default: 730 = 2 years)
            
        Returns:
            DataFrame with historical data or None if failed
        """
        
        if days is None:
            days = Config.DEFAULT_DAYS
        
        symbol = normalize_stock_symbol(symbol)
        stock_info = get_stock_info(symbol)
        
        if stock_info is None:
            print(f"  [ERROR] Stock '{symbol}' not found in database.")
            print(f"  Use --list to see available stocks.")
            return None
        
        stock_name, url_path = stock_info
        
        print(f"\n{'='*60}")
        print(f"Downloading: {stock_name} ({symbol})")
        print(f"{'='*60}")
        
        try:
            # Try multiple methods
            df = self._download_via_historical_page(url_path, days)

            if df is None or len(df) == 0:
                print("  [WARNING] Primary method failed, trying alternative...")
                df = self._download_via_ajax(url_path, days)

            if df is None or len(df) == 0:
                print("  [ERROR] Could not download data.")
                return None

            # Clean and format data
            df = self._clean_dataframe(df)
        except Exception as e:
            print(f"  [ERROR] Download failed for {symbol}: {e}")
            return None
        
        print(f"  [SUCCESS] Downloaded {len(df)} days of data")
        print(f"  Date range: {df['Date'].min()} to {df['Date'].max()}")
        
        return df
    
    def _download_via_historical_page(self, url_path: str, days: int) -> Optional[pd.DataFrame]:
        """Download data from the historical data page"""
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # Build URL for historical data
        url = f"{self.BASE_URL}/equities/{url_path}-historical-data"
        
        print(f"  Fetching from: {url}")
        
        for attempt in range(Config.RETRY_ATTEMPTS):
            try:
                # Add delay between requests
                if attempt > 0:
                    time.sleep(Config.DELAY_BETWEEN_REQUESTS * 2)
                
                # Make request
                response = self.session.get(
                    url,
                    timeout=Config.REQUEST_TIMEOUT,
                    headers=get_headers()
                )
                
                if response.status_code == 200:
                    # Parse HTML
                    soup = BeautifulSoup(response.text, 'html.parser')
                    
                    # Try to find the data table
                    df = self._parse_historical_table(soup)
                    
                    if df is not None and len(df) > 0:
                        return df
                
                elif response.status_code == 403:
                    print(f"  [WARNING] Access forbidden (attempt {attempt + 1})")
                    time.sleep(Config.DELAY_BETWEEN_REQUESTS * 3)
                
                elif response.status_code == 404:
                    print(f"  [ERROR] Page not found")
                    return None
                
                else:
                    print(f"  [WARNING] Status code: {response.status_code}")
                
            except requests.exceptions.Timeout:
                print(f"  [WARNING] Timeout (attempt {attempt + 1})")
            except requests.exceptions.RequestException as e:
                print(f"  [WARNING] Request error: {e}")
            except Exception as e:
                # A changed page layout must fail this ticker, not the run.
                print(f"  [WARNING] Could not parse historical page: {e}")
                return None
            
            time.sleep(Config.DELAY_BETWEEN_REQUESTS)
        
        return None
    
    def _parse_historical_table(self, soup: BeautifulSoup) -> Optional[pd.DataFrame]:
        """Parse the historical data table from HTML"""
        
        # Try different table selectors
        table_selectors = [
            'table.freeze-column-w-1',
            'table.genTbl',
            'table[data-test="historical-data-table"]',
            '#curr_table',
            'table.historical-data-table',
        ]
        
        table = None
        for selector in table_selectors:
            table = soup.select_one(selector)
            if table:
                break
        
        if table is None:
            # Try finding any table with price data
            tables = soup.find_all('table')
            for t in tables:
                text = t.get_text()
                if 'Price' in text or 'Close' in text or 'Open' in text:
                    table = t
                    break
        
        if table is None:
            print("  [WARNING] Could not find data table in HTML")
            return None
        
        # Extract data from table
        rows = []
        
        # Get header
        header_row = table.find('thead')
        if header_row:
            headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
        else:
            headers = ['Date', 'Price', 'Open', 'High', 'Low', 'Vol.', 'Change %']
        
        # Get data rows
        tbody = table.find('tbody')
        if tbody:
            data_rows = tbody.find_all('tr')
        else:
            data_rows = table.find_all('tr')[1:]  # Skip header
        
        for tr in data_rows:
            cells = tr.find_all(['td', 'th'])
            if len(cells) >= 5:
                row = [cell.get_text(strip=True) for cell in cells]
                rows.append(row)
        
        if not rows:
            print("  [WARNING] No data rows found in table")
            return None
        
        # Investing.com sometimes adds an eighth column (or renames/reorders
        # columns). Never assume the table width equals the seven fields we
        # use: map by header when possible, drop unknown extras, and only
        # fall back to positional names for a headerless table.
        expected_cols = ['Date', 'Price', 'Open', 'High', 'Low', 'Vol.', 'Change %']
        width = max(len(row) for row in rows)
        rows = [row[:width] + [None] * (width - len(row)) for row in rows]
        df = pd.DataFrame(rows)

        aliases = {
            'date': 'Date',
            'price': 'Price',
            'close': 'Price',
            'adj close': 'Price',
            'open': 'Open',
            'high': 'High',
            'low': 'Low',
            'vol.': 'Vol.',
            'vol': 'Vol.',
            'volume': 'Vol.',
            'change %': 'Change %',
            'change': 'Change %',
            '% change': 'Change %',
        }
        mapped = []
        seen = set()
        if len(headers) == width:
            for header in headers:
                name = aliases.get(str(header).strip().lower())
                if name is None or name in seen:
                    mapped.append(None)
                else:
                    mapped.append(name)
                    seen.add(name)
        if 'Date' not in seen or 'Price' not in seen:
            # Headerless or unrecognised header: positional fallback, with
            # any columns beyond the expected seven marked for removal.
            mapped = [
                expected_cols[i] if i < len(expected_cols) else None
                for i in range(width)
            ]
        df.columns = [
            name if name is not None else f'_extra_{i}'
            for i, name in enumerate(mapped)
        ]
        keep = [col for col in expected_cols if col in df.columns]
        if 'Date' not in keep or 'Price' not in keep:
            print(f"  [WARNING] Unexpected table columns: {headers}")
            return None
        return df[keep]
    
    def _download_via_ajax(self, url_path: str, days: int) -> Optional[pd.DataFrame]:
        """Try downloading via AJAX endpoint (alternative method)"""
        
        # This is a fallback method - may not work for all stocks
        print("  Trying AJAX method...")
        
        # For now, return None - this would require analyzing investing.com's AJAX endpoints
        return None
    
    def _clean_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and standardize the DataFrame"""
        
        # Rename columns to standard names
        column_mapping = {
            'Price': 'Close',
            'Vol.': 'Volume',
            'Change %': 'Change_Pct'
        }
        
        df = df.rename(columns=column_mapping)
        
        # Parse dates
        if 'Date' in df.columns:
            # Try multiple date formats
            date_formats = [
                '%b %d, %Y',  # Dec 31, 2024
                '%m/%d/%Y',   # 12/31/2024
                '%d/%m/%Y',   # 31/12/2024
                '%Y-%m-%d',   # 2024-12-31
            ]
            
            for fmt in date_formats:
                try:
                    df['Date'] = pd.to_datetime(df['Date'], format=fmt)
                    break
                except:
                    continue
            
            # If all formats fail, try flexible parsing
            if df['Date'].dtype == 'object':
                df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        
        # Clean numeric columns
        numeric_cols = ['Close', 'Open', 'High', 'Low', 'Volume', 'Change_Pct']
        
        for col in numeric_cols:
            if col in df.columns:
                if df[col].dtype == 'object':
                    df[col] = df[col].apply(clean_numeric_value)
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Sort by date (ascending)
        if 'Date' in df.columns:
            df = df.sort_values('Date', ascending=True)
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['Date'], keep='last')
        
        # Reset index
        df = df.reset_index(drop=True)
        
        # Remove rows with no date
        df = df.dropna(subset=['Date'])
        
        return df
    
    def save_to_csv(self, df: pd.DataFrame, symbol: str, 
                    filename: str = None) -> str:
        """
        Save DataFrame to CSV file.
        
        Args:
            df: DataFrame to save
            symbol: Stock symbol
            filename: Optional custom filename
            
        Returns:
            Path to saved file
        """
        
        if filename is None:
            filename = f"{symbol}.csv"
        
        filepath = os.path.join(Config.DATA_FOLDER, filename)
        
        # Save with standard format
        df.to_csv(filepath, index=False, date_format='%d/%m/%Y')
        
        print(f"  [SAVED] {filepath}")
        
        return filepath


# =============================================================================
# YAHOO FINANCE FALLBACK
# =============================================================================

class YahooFinanceDownloader:
    """
    Fallback downloader using Yahoo Finance.
    Works for international stocks and some NGX stocks.
    """
    
    # NGX stocks on Yahoo Finance have .LG suffix
    NGX_SUFFIX = ".LG"
    
    @staticmethod
    def download_stock(symbol: str, days: int = None, is_ngx: bool = False) -> Optional[pd.DataFrame]:
        """Download stock data from Yahoo Finance"""
        
        if not YFINANCE_AVAILABLE:
            print("  [WARNING] yfinance not installed. Run: pip install yfinance")
            return None
        
        if days is None:
            days = Config.DEFAULT_DAYS
        
        yahoo_symbol = symbol.upper()
        # Add NGX suffix if this is an NGX stock and suffix not present
        if is_ngx and not yahoo_symbol.endswith('.LG'):
            yahoo_symbol = f"{yahoo_symbol}.LG"
        
        print(f"  Trying Yahoo Finance: {yahoo_symbol}")
        
        try:
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)
            
            # Create Chrome-impersonating session with SSL verification disabled
            from curl_cffi.requests import Session as CurlSession
            session = CurlSession(verify=False, impersonate="chrome")
            
            # Download data
            ticker = yf.Ticker(yahoo_symbol, session=session)
            df = ticker.history(start=start_date, end=end_date)
            
            if df is None or len(df) == 0:
                print(f"  [WARNING] No data found on Yahoo Finance")
                return None
            
            # Reset index to get Date as column
            df = df.reset_index()
            
            # Rename columns
            df = df.rename(columns={
                'index': 'Date',
                'Adj Close': 'Close'
            })
            
            # Select relevant columns
            columns = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume']
            df = df[[c for c in columns if c in df.columns]]
            
            # Ensure Date is datetime type
            df['Date'] = pd.to_datetime(df['Date']).dt.tz_localize(None)
            
            print(f"  [SUCCESS] Downloaded {len(df)} days from Yahoo Finance")
            
            return df
            
        except Exception as e:
            print(f"  [ERROR] Yahoo Finance failed: {e}")
            return None


# =============================================================================
# MAIN DOWNLOADER CLASS
# =============================================================================

class StockDownloader:
    """
    Main stock downloader that tries multiple sources.
    """
    
    def __init__(self):
        self.investing_downloader = InvestingComDownloader()
        self.yahoo_downloader = YahooFinanceDownloader()
        self.download_history = []
    
    def download(self, symbol: str, days: int = None, 
                 save: bool = True) -> Optional[pd.DataFrame]:
        """
        Download stock data from available sources.
        
        Args:
            symbol: Stock symbol
            days: Number of days of history
            save: Whether to save to CSV
            
        Returns:
            DataFrame with stock data or None
        """
        
        symbol = normalize_stock_symbol(symbol)
        stock_info = get_stock_info(symbol)
        is_ngx = stock_info is not None
        
        df = None
        try:
            if is_ngx:
                # Try investing.com first for NGX stocks
                df = self.investing_downloader.download_stock(symbol, days)

                # If failed, try Yahoo Finance with suffix
                if df is None or len(df) < 10:
                    print("\n  Trying alternative source (Yahoo Finance)...")
                    df = self.yahoo_downloader.download_stock(symbol, days, is_ngx=True)
            else:
                # For US stocks, use yfinance directly
                print(f"\n  Downloading US stock from Yahoo Finance: {symbol}")
                df = self.yahoo_downloader.download_stock(symbol, days, is_ngx=False)
        except Exception as e:
            print(f"\n  [FAILED] {symbol} download raised: {e}")
            return None
        
        if df is None or len(df) == 0:
            print(f"\n  [FAILED] Could not download {symbol} from any source")
            return None
        
        # Save to CSV; a save failure should not discard downloaded data.
        if save:
            try:
                filepath = self.investing_downloader.save_to_csv(df, symbol)
                self.download_history.append({
                    'symbol': symbol,
                    'days': len(df),
                    'filepath': filepath,
                    'timestamp': datetime.now()
                })
            except Exception as e:
                print(f"  [WARNING] Could not save {symbol} CSV: {e}")
        
        return df
    
    def download_multiple(self, symbols: List[str], 
                          days: int = None) -> Dict[str, pd.DataFrame]:
        """
        Download data for multiple stocks.
        
        Args:
            symbols: List of stock symbols
            days: Number of days of history
            
        Returns:
            Dictionary of symbol -> DataFrame
        """
        
        results = {}
        total = len(symbols)
        
        for i, symbol in enumerate(symbols, 1):
            print(f"\n[{i}/{total}] Processing {symbol}...")
            
            try:
                df = self.download(symbol, days)
            except Exception as e:
                print(f"  [FAILED] {symbol} skipped: {e}")
                df = None

            if df is not None:
                results[symbol] = df
            
            # Delay between downloads to avoid rate limiting
            if i < total:
                delay = Config.DELAY_BETWEEN_REQUESTS + random.uniform(1, 3)
                print(f"  Waiting {delay:.1f}s before next download...")
                time.sleep(delay)
        
        return results
    
    def get_download_summary(self) -> str:
        """Get summary of download history"""
        
        if not self.download_history:
            return "No downloads yet."
        
        lines = [
            "Download History:",
            "-" * 50
        ]
        
        for item in self.download_history:
            lines.append(
                f"  {item['symbol']}: {item['days']} days -> {item['filepath']}"
            )
        
        return "\n".join(lines)


# =============================================================================
# COMMAND LINE INTERFACE
# =============================================================================

def list_available_stocks():
    """List all available NGX stocks"""
    
    print("\n" + "=" * 70)
    print("AVAILABLE NIGERIAN (NGX) STOCKS")
    print("=" * 70)
    
    # Group by first letter
    stocks_by_letter = {}
    for symbol, (name, _) in sorted(NGX_STOCKS.items()):
        first_letter = symbol[0]
        if first_letter not in stocks_by_letter:
            stocks_by_letter[first_letter] = []
        stocks_by_letter[first_letter].append((symbol, name))
    
    for letter in sorted(stocks_by_letter.keys()):
        print(f"\n[{letter}]")
        for symbol, name in stocks_by_letter[letter]:
            print(f"  {symbol:<15} - {name}")
    
    print(f"\n{'='*70}")
    print(f"Total: {len(NGX_STOCKS)} stocks available")
    print(f"{'='*70}")


def interactive_mode():
    """Run in interactive mode"""
    
    print("\n" + "=" * 70)
    print("STOCK DATA DOWNLOADER - INTERACTIVE MODE")
    print("=" * 70)
    
    downloader = StockDownloader()
    
    while True:
        print("\nOptions:")
        print("  1. Download a single stock")
        print("  2. Download multiple stocks")
        print("  3. List available NGX stocks")
        print("  4. Search for a stock")
        print("  5. Exit")
        
        choice = input("\nEnter choice (1-5): ").strip()
        
        if choice == '1':
            symbol = input("Enter stock symbol (e.g., DANGCEM): ").strip().upper()
            if symbol:
                days = input("Enter days of history (default: 730): ").strip()
                days = int(days) if days.isdigit() else 730
                
                downloader.download(symbol, days)
        
        elif choice == '2':
            symbols_input = input("Enter stock symbols separated by commas: ").strip()
            symbols = [s.strip().upper() for s in symbols_input.split(',') if s.strip()]
            
            if symbols:
                days = input("Enter days of history (default: 730): ").strip()
                days = int(days) if days.isdigit() else 730
                
                downloader.download_multiple(symbols, days)
        
        elif choice == '3':
            list_available_stocks()
        
        elif choice == '4':
            query = input("Enter search term: ").strip().lower()
            if query:
                print("\nMatching stocks:")
                for symbol, (name, _) in NGX_STOCKS.items():
                    if query in symbol.lower() or query in name.lower():
                        print(f"  {symbol:<15} - {name}")
        
        elif choice == '5':
            print("\nGoodbye!")
            break
        
        else:
            print("Invalid choice. Please try again.")


def main():
    """Main entry point"""
    
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Download historical stock data from investing.com',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python stock_downloader.py                     # Interactive mode
  python stock_downloader.py --stock DANGCEM     # Download single stock
  python stock_downloader.py --stock DANGCEM,GTCO,MTN  # Multiple stocks
  python stock_downloader.py --list              # List available stocks
  python stock_downloader.py --search bank       # Search stocks
        """
    )
    
    parser.add_argument(
        '--stock', '-s',
        type=str,
        help='Stock symbol(s) to download (comma-separated)'
    )
    
    parser.add_argument(
        '--days', '-d',
        type=int,
        default=730,
        help='Number of days of history (default: 730)'
    )
    
    parser.add_argument(
        '--list', '-l',
        action='store_true',
        help='List all available NGX stocks'
    )
    
    parser.add_argument(
        '--search',
        type=str,
        help='Search for stocks by name or symbol'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        help='Output folder (default: stock_data)'
    )
    
    args = parser.parse_args()
    
    # Set output folder
    if args.output:
        Config.DATA_FOLDER = args.output
        os.makedirs(Config.DATA_FOLDER, exist_ok=True)
    
    # Handle commands
    if args.list:
        list_available_stocks()
    
    elif args.search:
        query = args.search.lower()
        print(f"\nSearching for '{args.search}'...")
        print("-" * 50)
        found = False
        for symbol, (name, _) in NGX_STOCKS.items():
            if query in symbol.lower() or query in name.lower():
                print(f"  {symbol:<15} - {name}")
                found = True
        if not found:
            print("  No matching stocks found.")
    
    elif args.stock:
        symbols = [s.strip().upper() for s in args.stock.split(',')]
        
        downloader = StockDownloader()
        
        if len(symbols) == 1:
            downloader.download(symbols[0], args.days)
        else:
            downloader.download_multiple(symbols, args.days)
        
        print("\n" + downloader.get_download_summary())
    
    else:
        # Interactive mode
        interactive_mode()


if __name__ == "__main__":
    main()