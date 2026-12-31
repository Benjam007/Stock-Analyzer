"""
================================================================================
5X PENNY STOCK HUNTER PRO - ULTIMATE EDITION v2.0
================================================================================
A comprehensive Nigerian penny stock analysis tool designed to identify
stocks with the highest probability of achieving 5x returns in 12 months.

KEY FEATURES:
- Minimum 20 days of data (adaptive analysis)
- 10+ technical indicators
- Pattern recognition
- Support/Resistance detection
- Portfolio correlation analysis
- Backtesting module
- Multiple export formats (Text, CSV, Excel, HTML, Charts)

AUTHOR: Enhanced for Nigerian Stock Market
DATE: 2024
================================================================================
"""

# =============================================================================
# IMPORTS
# =============================================================================

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Rectangle
import seaborn as sns
from datetime import datetime, timedelta
import os
import sys
import json
import csv
from typing import Dict, List, Tuple, Optional, Union, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
from collections import defaultdict
import warnings
import traceback
from io import StringIO

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# Optional imports with fallback
SCIPY_AVAILABLE = False
EXCEL_AVAILABLE = False

try:
    from scipy import stats
    from scipy.signal import argrelextrema
    SCIPY_AVAILABLE = True
except ImportError:
    pass

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils.dataframe import dataframe_to_rows
    from openpyxl.chart import LineChart, Reference
    EXCEL_AVAILABLE = True
except ImportError:
    pass

# Set matplotlib style
def setup_plotting():
    """Configure matplotlib for consistent styling"""
    style_options = [
        'seaborn-v0_8-darkgrid',
        'seaborn-darkgrid',
        'seaborn',
        'ggplot',
        'default'
    ]
    
    for style in style_options:
        try:
            plt.style.use(style)
            break
        except OSError:
            continue
    
    plt.rcParams['figure.figsize'] = (12, 8)
    plt.rcParams['font.size'] = 10
    plt.rcParams['axes.titlesize'] = 12
    plt.rcParams['axes.labelsize'] = 10
    
    try:
        sns.set_palette("husl")
    except:
        pass

setup_plotting()

# =============================================================================
# ENUMERATIONS
# =============================================================================

class Rating(Enum):
    """Stock rating categories"""
    STRONG_BUY = "STRONG BUY"
    BUY = "BUY"
    HOLD = "HOLD"
    SELL = "SELL"
    STRONG_SELL = "STRONG SELL"
    INSUFFICIENT_DATA = "INSUFFICIENT DATA"
    
    def __str__(self):
        return self.value

class Trend(Enum):
    """Trend direction categories"""
    STRONG_UP = "STRONG UPTREND"
    UP = "UPTREND"
    NEUTRAL = "NEUTRAL"
    DOWN = "DOWNTREND"
    STRONG_DOWN = "STRONG DOWNTREND"
    
    def __str__(self):
        return self.value

class DataQuality(Enum):
    """Data quality levels for adaptive analysis"""
    EXCELLENT = "EXCELLENT"   # 120+ days, complete OHLCV
    GOOD = "GOOD"             # 60-119 days
    FAIR = "FAIR"             # 40-59 days
    LIMITED = "LIMITED"       # 30-39 days
    MINIMAL = "MINIMAL"       # 20-29 days
    INSUFFICIENT = "INSUFFICIENT"  # <20 days
    
    def __str__(self):
        return self.value

class SignalStrength(Enum):
    """Signal strength for indicators"""
    STRONG_BULLISH = "STRONG BULLISH"
    BULLISH = "BULLISH"
    NEUTRAL = "NEUTRAL"
    BEARISH = "BEARISH"
    STRONG_BEARISH = "STRONG BEARISH"
    
    def __str__(self):
        return self.value

class MarketRegime(Enum):
    """Market regime classification"""
    HIGH_VOLATILITY_BULL = "HIGH VOL BULL"
    LOW_VOLATILITY_BULL = "LOW VOL BULL"
    HIGH_VOLATILITY_BEAR = "HIGH VOL BEAR"
    LOW_VOLATILITY_BEAR = "LOW VOL BEAR"
    RANGING = "RANGING"
    
    def __str__(self):
        return self.value

# =============================================================================
# CONFIGURATION
# =============================================================================

@dataclass
class AnalysisConfig:
    """
    Master configuration for the analysis tool.
    All parameters can be customized here.
    """
    
    # === TARGET SETTINGS ===
    target_multiplier: float = 5.0      # 5x return target
    target_months: int = 12             # 12-month horizon
    
    # === PRICE FILTERS ===
    max_price: float = 50.0             # Maximum stock price (Naira)
    min_price: float = 0.10             # Minimum stock price (Naira)
    
    # === DATA REQUIREMENTS (KEY IMPROVEMENT: REDUCED TO 20 DAYS) ===
    min_data_days: int = 20             # Absolute minimum for any analysis
    limited_data_days: int = 30         # Limited analysis threshold
    fair_data_days: int = 40            # Fair analysis threshold
    good_data_days: int = 60            # Good/standard analysis threshold
    excellent_data_days: int = 120      # Full analysis threshold
    
    # === VOLUME REQUIREMENTS ===
    min_avg_volume: int = 10000         # Minimum average daily volume
    volume_spike_threshold: float = 2.0  # Volume spike multiplier
    
    # === SIMULATION SETTINGS ===
    monte_carlo_simulations: int = 2000  # Number of MC simulations
    trading_days_per_year: int = 252     # Trading days in a year
    confidence_level: float = 0.95       # Confidence level for VaR
    
    # === TECHNICAL INDICATOR PERIODS ===
    # RSI
    rsi_period: int = 14
    rsi_overbought: float = 70.0
    rsi_oversold: float = 30.0
    
    # MACD
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    
    # Bollinger Bands
    bollinger_period: int = 20
    bollinger_std: float = 2.0
    
    # ATR
    atr_period: int = 14
    
    # Stochastic
    stochastic_k_period: int = 14
    stochastic_d_period: int = 3
    stochastic_overbought: float = 80.0
    stochastic_oversold: float = 20.0
    
    # ADX
    adx_period: int = 14
    adx_strong_trend: float = 25.0
    
    # Williams %R
    williams_period: int = 14
    
    # Moving Averages
    ma_short: int = 10
    ma_medium: int = 20
    ma_long: int = 50
    ma_very_long: int = 200
    
    # === SCORING WEIGHTS ===
    weight_probability: float = 0.30     # 5x probability weight
    weight_growth: float = 0.25          # Growth potential weight
    weight_volatility: float = 0.20      # Volatility weight
    weight_momentum: float = 0.15        # Momentum weight
    weight_risk: float = 0.10            # Risk-adjusted weight
    
    # === FOLDER PATHS ===
    data_folder: str = 'stock_data'
    results_folder: str = '5x_results'
    charts_folder: str = '5x_charts'
    analysis_folder: str = 'stock_analysis'
    backtest_folder: str = 'backtests'
    export_folder: str = 'exports'
    
    # === OUTPUT OPTIONS ===
    generate_charts: bool = True
    generate_excel: bool = True
    generate_html: bool = True
    generate_csv: bool = True
    verbose: bool = True
    
    # === DISPLAY SETTINGS ===
    currency_symbol: str = "N"           # Nigerian Naira
    decimal_places: int = 2
    
    def to_dict(self) -> Dict:
        """Convert config to dictionary"""
        return asdict(self)
    
    def save_to_file(self, filepath: str):
        """Save configuration to JSON file"""
        with open(filepath, 'w', encoding='utf-8') as f:
            # Convert to dict, handling non-serializable types
            config_dict = {}
            for key, value in self.to_dict().items():
                config_dict[key] = value
            json.dump(config_dict, f, indent=4)
    
    @classmethod
    def load_from_file(cls, filepath: str) -> 'AnalysisConfig':
        """Load configuration from JSON file"""
        with open(filepath, 'r', encoding='utf-8') as f:
            config_dict = json.load(f)
        return cls(**config_dict)

# Create global configuration instance
CONFIG = AnalysisConfig()

# =============================================================================
# FOLDER SETUP
# =============================================================================

def setup_folders():
    """Create all required output folders"""
    folders = [
        CONFIG.data_folder,
        CONFIG.results_folder,
        CONFIG.charts_folder,
        CONFIG.analysis_folder,
        CONFIG.backtest_folder,
        CONFIG.export_folder
    ]
    
    for folder in folders:
        try:
            os.makedirs(folder, exist_ok=True)
        except Exception as e:
            print(f"Warning: Could not create folder {folder}: {e}")

setup_folders()

# =============================================================================
# LOGGING SYSTEM
# =============================================================================

class Logger:
    """
    Enhanced logging system with multiple output levels,
    error tracking, and performance metrics.
    """
    
    def __init__(self, log_file: str = None, verbose: bool = True):
        self.log_file = log_file or os.path.join(CONFIG.results_folder, 'analysis_log.txt')
        self.verbose = verbose
        self.logs: List[str] = []
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.info_logs: List[str] = []
        self.start_time = datetime.now()
        self.stock_logs: Dict[str, List[str]] = defaultdict(list)
    
    def _format_message(self, message: str, level: str) -> str:
        """Format log message with timestamp"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        return f"[{timestamp}] [{level:8}] {message}"
    
    def log(self, message: str, level: str = "INFO", 
            print_msg: bool = True, stock: str = None):
        """Log a message with optional stock association"""
        formatted = self._format_message(message, level)
        self.logs.append(formatted)
        
        if stock:
            self.stock_logs[stock].append(formatted)
        
        if level == "ERROR":
            self.errors.append(formatted)
            if print_msg:
                print(f"   [ERROR] {message}")
        elif level == "WARNING":
            self.warnings.append(formatted)
            if print_msg and self.verbose:
                print(f"   [WARN]  {message}")
        elif level == "INFO":
            self.info_logs.append(formatted)
            if print_msg and self.verbose:
                print(f"   [INFO]  {message}")
        elif level == "DEBUG" and self.verbose:
            if print_msg:
                print(f"   [DEBUG] {message}")
    
    def info(self, message: str, stock: str = None):
        """Log info message"""
        self.log(message, "INFO", stock=stock)
    
    def warning(self, message: str, stock: str = None):
        """Log warning message"""
        self.log(message, "WARNING", stock=stock)
    
    def error(self, message: str, stock: str = None):
        """Log error message"""
        self.log(message, "ERROR", stock=stock)
    
    def debug(self, message: str, stock: str = None):
        """Log debug message"""
        self.log(message, "DEBUG", print_msg=False, stock=stock)
    
    def section(self, title: str):
        """Print a section header"""
        if self.verbose:
            print(f"\n{'='*60}")
            print(f" {title}")
            print(f"{'='*60}")
    
    def subsection(self, title: str):
        """Print a subsection header"""
        if self.verbose:
            print(f"\n{'-'*40}")
            print(f" {title}")
            print(f"{'-'*40}")
    
    def progress(self, current: int, total: int, stock: str = ""):
        """Print progress indicator"""
        if self.verbose:
            pct = (current / total) * 100
            bar_length = 30
            filled = int(bar_length * current / total)
            bar = '█' * filled + '░' * (bar_length - filled)
            print(f"\r   [{bar}] {pct:5.1f}% ({current}/{total}) {stock[:20]:<20}", end='')
            if current == total:
                print()  # New line when complete
    
    def get_summary(self) -> Dict:
        """Get logging summary statistics"""
        duration = (datetime.now() - self.start_time).total_seconds()
        return {
            'total_logs': len(self.logs),
            'errors': len(self.errors),
            'warnings': len(self.warnings),
            'info': len(self.info_logs),
            'duration_seconds': duration,
            'stocks_logged': len(self.stock_logs)
        }
    
    def save(self):
        """Save all logs to file"""
        try:
            summary = self.get_summary()
            
            with open(self.log_file, 'w', encoding='utf-8') as f:
                f.write("=" * 70 + "\n")
                f.write("5X PENNY STOCK HUNTER - ANALYSIS LOG\n")
                f.write("=" * 70 + "\n\n")
                
                f.write("SESSION SUMMARY\n")
                f.write("-" * 40 + "\n")
                f.write(f"Started:    {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Ended:      {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Duration:   {summary['duration_seconds']:.1f} seconds\n")
                f.write(f"Total Logs: {summary['total_logs']}\n")
                f.write(f"Errors:     {summary['errors']}\n")
                f.write(f"Warnings:   {summary['warnings']}\n")
                f.write(f"Stocks:     {summary['stocks_logged']}\n")
                f.write("\n")
                
                f.write("=" * 70 + "\n")
                f.write("FULL LOG\n")
                f.write("=" * 70 + "\n\n")
                
                for log in self.logs:
                    f.write(log + "\n")
                
                if self.errors:
                    f.write("\n" + "=" * 70 + "\n")
                    f.write("ERROR SUMMARY\n")
                    f.write("=" * 70 + "\n\n")
                    for error in self.errors:
                        f.write(error + "\n")
                
                if self.warnings:
                    f.write("\n" + "=" * 70 + "\n")
                    f.write("WARNING SUMMARY\n")
                    f.write("=" * 70 + "\n\n")
                    for warning in self.warnings:
                        f.write(warning + "\n")
            
            return True
            
        except Exception as e:
            print(f"Could not save log file: {e}")
            return False

# Create global logger instance
logger = Logger(verbose=CONFIG.verbose)

# =============================================================================
# SAFE UTILITY FUNCTIONS
# =============================================================================

def safe_divide(numerator: float, denominator: float, 
                default: float = 0.0) -> float:
    """
    Safely divide two numbers, handling zero division and NaN.
    
    Args:
        numerator: The numerator
        denominator: The denominator
        default: Value to return if division fails
        
    Returns:
        Result of division or default value
    """
    if denominator == 0:
        return default
    if pd.isna(numerator) or pd.isna(denominator):
        return default
    try:
        result = numerator / denominator
        if np.isinf(result) or np.isnan(result):
            return default
        return result
    except:
        return default

def safe_pct_change(current: float, previous: float, 
                    default: float = 0.0) -> float:
    """
    Safely calculate percentage change.
    
    Args:
        current: Current value
        previous: Previous value
        default: Value to return if calculation fails
        
    Returns:
        Percentage change or default value
    """
    return safe_divide(current - previous, abs(previous), default) * 100

def safe_log(value: float, default: float = 0.0) -> float:
    """Safely calculate natural logarithm"""
    if value <= 0 or pd.isna(value):
        return default
    try:
        result = np.log(value)
        return result if not np.isnan(result) else default
    except:
        return default

def safe_sqrt(value: float, default: float = 0.0) -> float:
    """Safely calculate square root"""
    if value < 0 or pd.isna(value):
        return default
    try:
        return np.sqrt(value)
    except:
        return default

def safe_mean(values: Union[List, np.ndarray, pd.Series], 
              default: float = 0.0) -> float:
    """Safely calculate mean of values"""
    try:
        if isinstance(values, pd.Series):
            values = values.dropna()
        else:
            values = [v for v in values if not pd.isna(v)]
        
        if len(values) == 0:
            return default
        return np.mean(values)
    except:
        return default

def safe_std(values: Union[List, np.ndarray, pd.Series], 
             default: float = 0.0) -> float:
    """Safely calculate standard deviation"""
    try:
        if isinstance(values, pd.Series):
            values = values.dropna()
        else:
            values = [v for v in values if not pd.isna(v)]
        
        if len(values) < 2:
            return default
        return np.std(values, ddof=1)
    except:
        return default

def safe_percentile(values: Union[List, np.ndarray, pd.Series], 
                    percentile: float, default: float = 0.0) -> float:
    """Safely calculate percentile"""
    try:
        if isinstance(values, pd.Series):
            values = values.dropna().values
        else:
            values = np.array([v for v in values if not pd.isna(v)])
        
        if len(values) == 0:
            return default
        return np.percentile(values, percentile)
    except:
        return default

def clip_value(value: float, min_val: float, max_val: float) -> float:
    """Clip value to specified range"""
    if pd.isna(value):
        return (min_val + max_val) / 2
    return max(min_val, min(max_val, value))

def is_valid_number(value: Any) -> bool:
    """Check if value is a valid number"""
    if value is None:
        return False
    if isinstance(value, (int, float)):
        return not (np.isnan(value) or np.isinf(value))
    return False

# =============================================================================
# FORMATTING UTILITIES
# =============================================================================

def format_currency(value: float, symbol: str = None, 
                    decimals: int = 2) -> str:
    """Format value as currency"""
    if symbol is None:
        symbol = CONFIG.currency_symbol
    
    if pd.isna(value):
        return f"{symbol}0.00"
    
    try:
        return f"{symbol}{value:,.{decimals}f}"
    except:
        return f"{symbol}0.00"

def format_percentage(value: float, decimals: int = 1, 
                      include_sign: bool = False) -> str:
    """Format value as percentage"""
    if pd.isna(value):
        return "0.0%"
    
    try:
        if include_sign and value > 0:
            return f"+{value:.{decimals}f}%"
        return f"{value:.{decimals}f}%"
    except:
        return "0.0%"

def format_number(value: float, decimals: int = 2, 
                  use_suffix: bool = True) -> str:
    """Format large numbers with K/M/B suffixes"""
    if pd.isna(value):
        return "N/A"
    
    try:
        abs_value = abs(value)
        
        if use_suffix:
            if abs_value >= 1_000_000_000:
                return f"{value/1_000_000_000:.{decimals}f}B"
            elif abs_value >= 1_000_000:
                return f"{value/1_000_000:.{decimals}f}M"
            elif abs_value >= 1_000:
                return f"{value/1_000:.{decimals}f}K"
        
        return f"{value:,.{decimals}f}"
    except:
        return "N/A"

def format_ratio(value: float, decimals: int = 2) -> str:
    """Format value as ratio"""
    if pd.isna(value):
        return "N/A"
    try:
        return f"{value:.{decimals}f}"
    except:
        return "N/A"

def get_rating_color(rating: Union[Rating, str]) -> str:
    """Get color code for rating"""
    rating_str = str(rating)
    colors = {
        'STRONG BUY': '#00AA00',    # Dark Green
        'BUY': '#66CC66',            # Light Green
        'HOLD': '#FFCC00',           # Yellow
        'SELL': '#FF6666',           # Light Red
        'STRONG SELL': '#CC0000',    # Dark Red
        'INSUFFICIENT DATA': '#808080'  # Gray
    }
    return colors.get(rating_str, '#808080')

def get_trend_color(trend: Union[Trend, str]) -> str:
    """Get color code for trend"""
    trend_str = str(trend)
    colors = {
        'STRONG UPTREND': '#00AA00',
        'UPTREND': '#66CC66',
        'NEUTRAL': '#FFCC00',
        'DOWNTREND': '#FF6666',
        'STRONG DOWNTREND': '#CC0000'
    }
    return colors.get(trend_str, '#808080')

# =============================================================================
# DATA QUALITY ASSESSMENT
# =============================================================================

class DataQualityAssessor:
    """
    Comprehensive data quality assessment for adaptive analysis.
    Determines what analysis is possible based on available data.
    """
    
    @staticmethod
    def assess(df: pd.DataFrame, stock_name: str = "Unknown") -> Dict:
        """
        Perform comprehensive data quality assessment.
        
        Args:
            df: DataFrame with stock data
            stock_name: Name of the stock for logging
            
        Returns:
            Dictionary with quality metrics and capabilities
        """
        
        # Handle None or empty DataFrame
        if df is None or len(df) == 0:
            return DataQualityAssessor._empty_quality_report(stock_name)
        
        # Initialize assessment
        issues = []
        recommendations = []
        capabilities = []
        
        # === DATA LENGTH ASSESSMENT ===
        data_days = len(df)
        
        if data_days >= CONFIG.excellent_data_days:
            quality_level = DataQuality.EXCELLENT
            length_score = 100
        elif data_days >= CONFIG.good_data_days:
            quality_level = DataQuality.GOOD
            length_score = 80
        elif data_days >= CONFIG.fair_data_days:
            quality_level = DataQuality.FAIR
            length_score = 60
        elif data_days >= CONFIG.limited_data_days:
            quality_level = DataQuality.LIMITED
            length_score = 40
        elif data_days >= CONFIG.min_data_days:
            quality_level = DataQuality.MINIMAL
            length_score = 25
        else:
            quality_level = DataQuality.INSUFFICIENT
            length_score = 0
            issues.append(f"Only {data_days} days of data (minimum: {CONFIG.min_data_days})")
        
        # === COLUMN AVAILABILITY ===
        has_close = 'Close' in df.columns and df['Close'].notna().any()
        has_open = 'Open' in df.columns and df['Open'].notna().any()
        has_high = 'High' in df.columns and df['High'].notna().any()
        has_low = 'Low' in df.columns and df['Low'].notna().any()
        has_volume = 'Volume' in df.columns and df['Volume'].notna().any()
        has_ohlc = has_open and has_high and has_low and has_close
        
        if not has_close:
            issues.append("Missing Close price data")
        if not has_volume:
            issues.append("Missing Volume data")
            recommendations.append("Volume analysis will be limited")
        if not has_ohlc:
            issues.append("Incomplete OHLC data")
            recommendations.append("ATR and candlestick patterns unavailable")
        
        # === COMPLETENESS CALCULATION ===
        completeness_scores = {}
        
        if has_close:
            close_completeness = (df['Close'].notna().sum() / len(df)) * 100
            completeness_scores['Close'] = close_completeness
        else:
            close_completeness = 0
            completeness_scores['Close'] = 0
        
        if has_volume:
            volume_completeness = (df['Volume'].notna().sum() / len(df)) * 100
            completeness_scores['Volume'] = volume_completeness
            
            # Check for zero volume days
            if has_close:
                zero_volume_pct = (df['Volume'] == 0).sum() / len(df) * 100
                if zero_volume_pct > 50:
                    issues.append(f"{zero_volume_pct:.1f}% of days have zero volume")
                    recommendations.append("Stock may have liquidity issues")
        else:
            completeness_scores['Volume'] = 0
        
        if has_ohlc:
            ohlc_completeness = min(
                (df['Open'].notna().sum() / len(df)) * 100,
                (df['High'].notna().sum() / len(df)) * 100,
                (df['Low'].notna().sum() / len(df)) * 100,
                close_completeness
            )
            completeness_scores['OHLC'] = ohlc_completeness
        else:
            completeness_scores['OHLC'] = 0
        
        overall_completeness = safe_mean(list(completeness_scores.values()))
        
        # === DATA GAPS ANALYSIS ===
        gap_info = DataQualityAssessor._analyze_gaps(df)
        if gap_info['large_gaps'] > 0:
            issues.append(f"{gap_info['large_gaps']} gaps > 5 trading days")
        if gap_info['max_gap_days'] > 10:
            issues.append(f"Largest gap: {gap_info['max_gap_days']} days")
            recommendations.append("Data may have significant discontinuities")
        
        # === PRICE QUALITY CHECKS ===
        price_quality = DataQualityAssessor._check_price_quality(df)
        if price_quality['has_negative']:
            issues.append("Contains negative prices")
        if price_quality['has_zero']:
            issues.append("Contains zero prices")
        if price_quality['extreme_moves'] > 5:
            issues.append(f"{price_quality['extreme_moves']} days with >50% moves")
            recommendations.append("Check for stock splits or data errors")
        
        # === VOLUME QUALITY CHECKS ===
        if has_volume:
            volume_quality = DataQualityAssessor._check_volume_quality(df)
            if volume_quality['zero_volume_pct'] > 30:
                recommendations.append("High percentage of zero-volume days")
        
        # === CALCULATE OVERALL QUALITY SCORE ===
        column_score = (
            (has_close * 40) + 
            (has_volume * 25) + 
            (has_ohlc * 35)
        )
        
        quality_score = (
            length_score * 0.35 +
            overall_completeness * 0.35 +
            column_score * 0.30
        )
        
        # === DETERMINE ANALYSIS CAPABILITIES ===
        capabilities = DataQualityAssessor._determine_capabilities(
            data_days, has_close, has_volume, has_ohlc
        )
        
        # === BUILD RESULT ===
        result = {
            'stock': stock_name,
            'quality_level': quality_level,
            'quality_score': round(quality_score, 1),
            'data_days': data_days,
            
            # Completeness
            'overall_completeness': round(overall_completeness, 1),
            'completeness_scores': completeness_scores,
            
            # Column availability
            'has_close': has_close,
            'has_volume': has_volume,
            'has_ohlc': has_ohlc,
            
            # Component scores
            'length_score': length_score,
            'column_score': column_score,
            
            # Gaps
            'gap_info': gap_info,
            
            # Price quality
            'price_quality': price_quality,
            
            # Issues and recommendations
            'issues': issues if issues else ['No significant issues detected'],
            'recommendations': recommendations if recommendations else ['Data quality is adequate'],
            
            # Capabilities
            'capabilities': capabilities,
            'can_analyze': quality_level != DataQuality.INSUFFICIENT and has_close,
            
            # Date range
            'start_date': df['Date'].min() if 'Date' in df.columns else None,
            'end_date': df['Date'].max() if 'Date' in df.columns else None
        }
        
        return result
    
    @staticmethod
    def _empty_quality_report(stock_name: str) -> Dict:
        """Return empty quality report for invalid data"""
        return {
            'stock': stock_name,
            'quality_level': DataQuality.INSUFFICIENT,
            'quality_score': 0,
            'data_days': 0,
            'overall_completeness': 0,
            'completeness_scores': {},
            'has_close': False,
            'has_volume': False,
            'has_ohlc': False,
            'length_score': 0,
            'column_score': 0,
            'gap_info': {'large_gaps': 0, 'max_gap_days': 0},
            'price_quality': {},
            'issues': ['No data available'],
            'recommendations': ['Provide valid stock data'],
            'capabilities': [],
            'can_analyze': False,
            'start_date': None,
            'end_date': None
        }
    
    @staticmethod
    def _analyze_gaps(df: pd.DataFrame) -> Dict:
        """Analyze gaps in the data"""
        result = {
            'large_gaps': 0,
            'max_gap_days': 0,
            'avg_gap_days': 0,
            'gap_dates': []
        }
        
        if 'Date' not in df.columns or len(df) < 2:
            return result
        
        try:
            # Ensure Date is datetime
            dates = pd.to_datetime(df['Date'])
            date_diffs = dates.diff().dt.days.dropna()
            
            if len(date_diffs) == 0:
                return result
            
            # Count large gaps (more than 5 trading days ~ 7 calendar days)
            large_gaps = date_diffs[date_diffs > 7]
            result['large_gaps'] = len(large_gaps)
            result['max_gap_days'] = int(date_diffs.max()) if len(date_diffs) > 0 else 0
            result['avg_gap_days'] = float(date_diffs.mean()) if len(date_diffs) > 0 else 0
            
            # Record dates of large gaps
            if len(large_gaps) > 0:
                gap_indices = large_gaps.index.tolist()[:5]  # First 5 gaps
                result['gap_dates'] = [
                    dates.iloc[i].strftime('%Y-%m-%d') if i < len(dates) else 'Unknown'
                    for i in gap_indices
                ]
        except Exception as e:
            logger.debug(f"Gap analysis error: {e}")
        
        return result
    
    @staticmethod
    def _check_price_quality(df: pd.DataFrame) -> Dict:
        """Check price data quality"""
        result = {
            'has_negative': False,
            'has_zero': False,
            'extreme_moves': 0,
            'suspicious_values': 0
        }
        
        if 'Close' not in df.columns:
            return result
        
        try:
            close = df['Close'].dropna()
            
            result['has_negative'] = (close < 0).any()
            result['has_zero'] = (close == 0).any()
            
            # Check for extreme daily moves (>50%)
            if len(close) > 1:
                returns = close.pct_change().dropna()
                result['extreme_moves'] = int((returns.abs() > 0.5).sum())
            
            # Check for suspicious values (outliers)
            if len(close) > 10:
                mean_price = close.mean()
                std_price = close.std()
                if std_price > 0:
                    z_scores = (close - mean_price) / std_price
                    result['suspicious_values'] = int((z_scores.abs() > 4).sum())
        
        except Exception as e:
            logger.debug(f"Price quality check error: {e}")
        
        return result
    
    @staticmethod
    def _check_volume_quality(df: pd.DataFrame) -> Dict:
        """Check volume data quality"""
        result = {
            'zero_volume_pct': 0,
            'avg_volume': 0,
            'volume_volatility': 0
        }
        
        if 'Volume' not in df.columns:
            return result
        
        try:
            volume = df['Volume'].dropna()
            
            if len(volume) > 0:
                result['zero_volume_pct'] = (volume == 0).sum() / len(volume) * 100
                result['avg_volume'] = float(volume.mean())
                
                if volume.mean() > 0:
                    result['volume_volatility'] = float(volume.std() / volume.mean())
        
        except Exception as e:
            logger.debug(f"Volume quality check error: {e}")
        
        return result
    
    @staticmethod
    def _determine_capabilities(data_days: int, has_close: bool, 
                                 has_volume: bool, has_ohlc: bool) -> List[str]:
        """Determine what analysis capabilities are available"""
        capabilities = []
        
        if not has_close:
            return ["No analysis possible without price data"]
        
        # Based on data length
        if data_days >= 20:
            capabilities.extend([
                "Basic price analysis",
                "Simple returns calculation",
                "Basic volatility (20-day)",
                "Short-term momentum",
                "Basic trend detection"
            ])
        
        if data_days >= 30:
            capabilities.extend([
                "RSI calculation",
                "Stochastic oscillator",
                "Williams %R",
                "Basic Monte Carlo (limited)"
            ])
        
        if data_days >= 40:
            capabilities.extend([
                "20-day moving average",
                "Bollinger Bands (20-period)",
                "Improved Monte Carlo",
                "Drawdown analysis"
            ])
        
        if data_days >= 60:
            capabilities.extend([
                "50-day moving average",
                "Standard Monte Carlo",
                "Risk metrics (VaR, Sharpe)",
                "Pattern recognition (basic)"
            ])
        
        if data_days >= 100:
            capabilities.extend([
                "MACD indicator",
                "ADX trend strength",
                "100-day moving average",
                "Full Monte Carlo simulation",
                "Comprehensive pattern recognition"
            ])
        
        if data_days >= 200:
            capabilities.extend([
                "200-day moving average",
                "Long-term trend analysis",
                "Historical regime detection"
            ])
        
        # Based on available columns
        if has_volume:
            capabilities.append("Volume analysis")
            if data_days >= 30:
                capabilities.append("OBV (On-Balance Volume)")
            if data_days >= 40:
                capabilities.append("Volume profile")
                capabilities.append("Liquidity scoring")
        
        if has_ohlc:
            capabilities.append("OHLC analysis")
            if data_days >= 30:
                capabilities.append("ATR (Average True Range)")
                capabilities.append("Candlestick patterns")
            if data_days >= 40:
                capabilities.append("Support/Resistance detection")
        
        return capabilities
    
    @staticmethod
    def get_analysis_mode(quality: Dict) -> str:
        """
        Determine the appropriate analysis mode based on data quality.
        
        Returns:
            'full', 'standard', 'limited', or 'minimal'
        """
        if not quality.get('can_analyze', False):
            return 'none'
        
        level = quality.get('quality_level', DataQuality.INSUFFICIENT)
        
        if level == DataQuality.EXCELLENT:
            return 'full'
        elif level == DataQuality.GOOD:
            return 'standard'
        elif level in [DataQuality.FAIR, DataQuality.LIMITED]:
            return 'limited'
        elif level == DataQuality.MINIMAL:
            return 'minimal'
        else:
            return 'none'

# =============================================================================
# ENHANCED DATA LOADER - FIXED VERSION
# =============================================================================

class DataLoader:
    """
    Enhanced data loader with comprehensive validation, cleaning,
    and support for multiple data formats.
    
    FIXED: Handles pandas Series boolean ambiguity errors
    """
    
    def __init__(self):
        self.loaded_stocks: Dict[str, pd.DataFrame] = {}
        self.quality_reports: Dict[str, Dict] = {}
        self.failed_stocks: Dict[str, str] = {}
        self.load_stats = {
            'attempted': 0,
            'successful': 0,
            'failed': 0
        }
    
    def load_stock(self, stock_name: str, 
                   force_reload: bool = False) -> Optional[pd.DataFrame]:
        """
        Load and validate stock data from CSV file.
        """
        
        self.load_stats['attempted'] += 1
        
        # Check cache
        if not force_reload and stock_name in self.loaded_stocks:
            return self.loaded_stocks[stock_name]
        
        # Build file path
        csv_path = os.path.join(CONFIG.data_folder, f"{stock_name}.csv")
        
        # Check file exists
        if not os.path.exists(csv_path):
            error_msg = f"File not found: {csv_path}"
            self.failed_stocks[stock_name] = error_msg
            logger.error(f"{stock_name}: {error_msg}")
            self.load_stats['failed'] += 1
            return None
        
        try:
            # Step 1: Load CSV with encoding detection
            df = self._try_load_csv(csv_path, stock_name)
            if df is None or len(df) == 0:
                self.load_stats['failed'] += 1
                return None
            
            # Step 2: Standardize column names
            df = self._standardize_columns(df, stock_name)
            
            # Step 3: Validate required columns exist
            if 'Close' not in df.columns:
                error_msg = "No Close price column found"
                self.failed_stocks[stock_name] = error_msg
                logger.error(f"{stock_name}: {error_msg}")
                self.load_stats['failed'] += 1
                return None
            
            # Step 4: Parse dates
            df = self._parse_dates(df, stock_name)
            
            # Step 5: Clean numeric columns
            df = self._clean_numeric_columns(df, stock_name)
            
            # Step 6: Validate and clean data
            df = self._validate_and_clean(df, stock_name)
            
            if df is None or len(df) == 0:
                self.load_stats['failed'] += 1
                return None
            
            # Step 7: Check minimum data requirement
            if len(df) < CONFIG.min_data_days:
                error_msg = f"Only {len(df)} days (minimum: {CONFIG.min_data_days})"
                self.failed_stocks[stock_name] = error_msg
                logger.warning(f"{stock_name}: {error_msg}")
                self.load_stats['failed'] += 1
                return None
            
            # Step 8: Calculate derived columns
            df = self._calculate_derived_columns(df, stock_name)
            
            # Step 9: Assess data quality
            quality = DataQualityAssessor.assess(df, stock_name)
            self.quality_reports[stock_name] = quality
            
            # Step 10: Store and return
            self.loaded_stocks[stock_name] = df
            self.load_stats['successful'] += 1
            
            logger.info(
                f"{stock_name}: Loaded {len(df)} days "
                f"({quality['quality_level'].value} quality, "
                f"score: {quality['quality_score']:.0f})"
            )
            
            return df
            
        except Exception as e:
            error_msg = f"Load error: {str(e)}"
            self.failed_stocks[stock_name] = error_msg
            logger.error(f"{stock_name}: {error_msg}")
            self.load_stats['failed'] += 1
            return None
    
    def _try_load_csv(self, csv_path: str, 
                       stock_name: str) -> Optional[pd.DataFrame]:
        """Try loading CSV with multiple encodings"""
        
        encodings = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1', 'utf-16', 'ascii']
        
        for encoding in encodings:
            try:
                df = pd.read_csv(csv_path, encoding=encoding)
                if df is not None and len(df) > 0 and len(df.columns) > 0:
                    return df
            except UnicodeDecodeError:
                continue
            except pd.errors.ParserError as e:
                continue
            except Exception as e:
                continue
        
        error_msg = "Could not decode file with any supported encoding"
        self.failed_stocks[stock_name] = error_msg
        logger.error(f"{stock_name}: {error_msg}")
        return None
    
    def _standardize_columns(self, df: pd.DataFrame, 
                              stock_name: str) -> pd.DataFrame:
        """Standardize column names"""
        
        # Clean whitespace from column names
        df.columns = df.columns.str.strip()
        
        # Convert columns to list for easier handling
        columns_list = df.columns.tolist()
        
        # Comprehensive column mapping
        column_mapping = {
            # Close price variations
            'Price': 'Close', 'price': 'Close', 'PRICE': 'Close',
            'Close Price': 'Close', 'Last Price': 'Close', 'Last': 'Close',
            'Adj Close': 'Close', 'Adj. Close': 'Close', 'Adjusted Close': 'Close',
            'Closing Price': 'Close', 'close': 'Close', 'CLOSE': 'Close',
            'LTP': 'Close', 'Prev Close': 'Close',
            
            # Open price variations
            'open': 'Open', 'OPEN': 'Open', 'Open Price': 'Open',
            'Opening Price': 'Open', 'opening': 'Open',
            
            # High price variations
            'high': 'High', 'HIGH': 'High', 'High Price': 'High',
            'Highest': 'High', 'Max': 'High', 'max': 'High',
            
            # Low price variations
            'low': 'Low', 'LOW': 'Low', 'Low Price': 'Low',
            'Lowest': 'Low', 'Min': 'Low', 'min': 'Low',
            
            # Volume variations
            'Vol.': 'Volume', 'Vol': 'Volume', 'vol': 'Volume',
            'VOLUME': 'Volume', 'volume': 'Volume', 'Turnover': 'Volume',
            'Trade Volume': 'Volume', 'Shares': 'Volume', 'Qty': 'Volume',
            'Quantity': 'Volume',
            
            # Date variations
            'DATE': 'Date', 'date': 'Date', 'Time': 'Date',
            'time': 'Date', 'Timestamp': 'Date', 'timestamp': 'Date',
            'Trading Date': 'Date', 'Trade Date': 'Date',
            
            # Change variations
            'Change %': 'Change_Pct', 'Change%': 'Change_Pct',
            'change %': 'Change_Pct', '% Change': 'Change_Pct',
            '%Change': 'Change_Pct', 'Pct Change': 'Change_Pct',
            'Percent Change': 'Change_Pct', 'change': 'Change_Pct',
            'Chg%': 'Change_Pct'
        }
        
        # Apply mapping
        for old_col, new_col in column_mapping.items():
            if old_col in columns_list and new_col not in columns_list:
                df = df.rename(columns={old_col: new_col})
                columns_list = df.columns.tolist()  # Update list
        
        # Try to detect Date column if not found
        if 'Date' not in df.columns:
            first_col = df.columns[0]
            try:
                # Get first non-null value
                first_val = df[first_col].dropna().iloc[0] if len(df[first_col].dropna()) > 0 else None
                if first_val is not None:
                    sample = str(first_val)
                    # Try to parse as date
                    pd.to_datetime(sample, dayfirst=True)
                    df = df.rename(columns={first_col: 'Date'})
            except:
                pass
        
        # Try to detect Close column if not found
        if 'Close' not in df.columns:
            # Look for numeric columns
            numeric_cols = []
            for col in df.columns:
                try:
                    # Check if column can be converted to numeric
                    test_series = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce')
                    if test_series.notna().sum() > len(df) * 0.5:
                        numeric_cols.append(col)
                except:
                    pass
            
            # Exclude obvious non-price columns
            exclude_patterns = ['volume', 'vol', 'qty', 'quantity', 'shares', 'date', 'time']
            price_candidates = [
                col for col in numeric_cols 
                if not any(p in col.lower() for p in exclude_patterns)
            ]
            
            if price_candidates:
                df = df.rename(columns={price_candidates[0]: 'Close'})
        
        return df
    
    def _parse_dates(self, df: pd.DataFrame, stock_name: str) -> pd.DataFrame:
        """Parse date column with multiple format attempts"""
        
        if 'Date' not in df.columns:
            # Create a simple date index
            df['Date'] = pd.date_range(
                end=datetime.now(), 
                periods=len(df), 
                freq='B'
            )
            logger.warning(f"{stock_name}: No date column found, using generated dates")
            return df
        
        # Get the date column
        date_col = df['Date'].copy()
        
        # If already datetime, return
        if pd.api.types.is_datetime64_any_dtype(date_col):
            return df
        
        # Convert to string for parsing
        date_col = date_col.astype(str).str.strip()
        
        # List of date formats to try
        date_formats = [
            '%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d', '%Y/%m/%d',
            '%d-%m-%Y', '%d.%m.%Y', '%Y%m%d', '%d %b %Y',
            '%d-%b-%Y', '%d %B %Y', '%b %d, %Y', '%B %d, %Y',
            '%d/%m/%y', '%m/%d/%y'
        ]
        
        # Try each format
        for fmt in date_formats:
            try:
                parsed = pd.to_datetime(date_col, format=fmt, errors='coerce')
                # Check if most dates were parsed successfully
                if parsed.notna().sum() > len(df) * 0.5:
                    df['Date'] = parsed
                    return df
            except:
                continue
        
        # Try flexible parsing with dayfirst
        try:
            parsed = pd.to_datetime(date_col, dayfirst=True, errors='coerce')
            if parsed.notna().sum() > len(df) * 0.5:
                df['Date'] = parsed
                return df
        except:
            pass
        
        # Last resort: coerce all
        try:
            df['Date'] = pd.to_datetime(date_col, errors='coerce')
        except:
            # Generate dates if all else fails
            df['Date'] = pd.date_range(
                end=datetime.now(), 
                periods=len(df), 
                freq='B'
            )
            logger.warning(f"{stock_name}: Date parsing failed, using generated dates")
        
        return df
    
    def _clean_numeric_columns(self, df: pd.DataFrame, 
                                stock_name: str) -> pd.DataFrame:
        """Clean and convert numeric columns"""
        
        numeric_columns = ['Open', 'High', 'Low', 'Close', 'Volume']
        
        for col in numeric_columns:
            if col not in df.columns:
                continue
            
            # Check if already numeric
            if pd.api.types.is_numeric_dtype(df[col]):
                continue
            
            # Convert to string and clean
            col_data = df[col].astype(str).str.strip()
            
            # Remove common formatting characters
            col_data = col_data.str.replace(',', '', regex=False)
            col_data = col_data.str.replace(' ', '', regex=False)
            col_data = col_data.str.replace('$', '', regex=False)
            col_data = col_data.str.replace('₦', '', regex=False)
            col_data = col_data.str.replace('+', '', regex=False)
            
            # Handle volume suffixes
            if col == 'Volume':
                col_data = col_data.apply(self._parse_volume_string)
            
            # Convert to numeric
            df[col] = pd.to_numeric(col_data, errors='coerce')
        
        # Handle Change_Pct column
        if 'Change_Pct' in df.columns:
            if not pd.api.types.is_numeric_dtype(df['Change_Pct']):
                col_data = df['Change_Pct'].astype(str).str.strip()
                col_data = col_data.str.replace('%', '', regex=False)
                col_data = col_data.str.replace(',', '', regex=False)
                col_data = col_data.str.replace('+', '', regex=False)
                df['Change_Pct'] = pd.to_numeric(col_data, errors='coerce')
        
        return df
    
    def _parse_volume_string(self, val) -> float:
        """Parse volume string with K/M/B suffixes"""
        
        # Handle None/NaN
        if val is None:
            return np.nan
        
        # Handle numeric types
        if isinstance(val, (int, float)):
            if np.isnan(val):
                return np.nan
            return float(val)
        
        # Handle string
        if isinstance(val, str):
            val = val.strip().upper()
            
            # Handle empty or placeholder values
            if val in ['', '-', 'N/A', 'NA', 'NULL', 'NONE', 'NAN']:
                return np.nan
            
            try:
                # Check for suffixes
                if val.endswith('B'):
                    return float(val[:-1]) * 1_000_000_000
                elif val.endswith('M'):
                    return float(val[:-1]) * 1_000_000
                elif val.endswith('K'):
                    return float(val[:-1]) * 1_000
                else:
                    return float(val)
            except (ValueError, TypeError):
                return np.nan
        
        return np.nan
    
    def _validate_and_clean(self, df: pd.DataFrame, 
                            stock_name: str) -> Optional[pd.DataFrame]:
        """Validate and clean the dataframe"""
        
        # Ensure Date column exists
        if 'Date' not in df.columns:
            logger.error(f"{stock_name}: No Date column after processing")
            return None
        
        # Ensure Close column exists
        if 'Close' not in df.columns:
            logger.error(f"{stock_name}: No Close column after processing")
            return None
        
        # Remove rows with invalid dates
        initial_len = len(df)
        date_mask = df['Date'].notna()
        df = df[date_mask].copy()
        
        if len(df) < initial_len:
            logger.debug(f"{stock_name}: Removed {initial_len - len(df)} rows with invalid dates")
        
        if len(df) == 0:
            logger.error(f"{stock_name}: No valid dates found")
            return None
        
        # Remove rows with invalid Close prices
        initial_len = len(df)
        close_mask = df['Close'].notna() & (df['Close'] > 0)
        df = df[close_mask].copy()
        
        if len(df) < initial_len:
            logger.debug(f"{stock_name}: Removed {initial_len - len(df)} rows with invalid prices")
        
        if len(df) == 0:
            logger.error(f"{stock_name}: No valid prices found")
            return None
        
        # Sort by date (ascending)
        df = df.sort_values('Date', ascending=True)
        
        # Remove duplicates (keep last)
        df = df.drop_duplicates(subset=['Date'], keep='last')
        
        # Reset index
        df = df.reset_index(drop=True)
        
        return df
    
    def _calculate_derived_columns(self, df: pd.DataFrame, 
                                    stock_name: str) -> pd.DataFrame:
        """Calculate derived columns like returns and moving averages"""
        
        n = len(df)
        
        # === RETURNS ===
        df['Returns'] = df['Close'].pct_change()
        
        # Log returns (safe calculation)
        close_vals = df['Close'].values
        prev_close_vals = df['Close'].shift(1).values
        
        log_returns = np.full(n, np.nan)
        for i in range(1, n):
            if close_vals[i] > 0 and prev_close_vals[i] > 0:
                log_returns[i] = np.log(close_vals[i] / prev_close_vals[i])
        
        df['Log_Returns'] = log_returns
        
        # === MOVING AVERAGES (Adaptive based on data length) ===
        ma_periods = [
            (5, 3), (10, 5), (20, 10), (50, 25), (100, 50), (200, 100)
        ]
        
        for period, min_periods in ma_periods:
            if n >= period:
                df[f'MA_{period}'] = df['Close'].rolling(
                    window=period, min_periods=min_periods
                ).mean()
        
        # === EXPONENTIAL MOVING AVERAGES ===
        if n >= 12:
            df['EMA_12'] = df['Close'].ewm(span=12, adjust=False).mean()
        if n >= 26:
            df['EMA_26'] = df['Close'].ewm(span=26, adjust=False).mean()
        
        # === VOLATILITY (Rolling) ===
        if n >= 20:
            df['Volatility_20'] = df['Returns'].rolling(window=20).std() * np.sqrt(252)
        
        # === PRICE RANGE ===
        if 'High' in df.columns and 'Low' in df.columns:
            high_vals = df['High'].values
            low_vals = df['Low'].values
            close_vals = df['Close'].values
            
            daily_range = np.full(n, np.nan)
            daily_range_pct = np.full(n, np.nan)
            
            for i in range(n):
                if not np.isnan(high_vals[i]) and not np.isnan(low_vals[i]):
                    daily_range[i] = high_vals[i] - low_vals[i]
                    if close_vals[i] > 0:
                        daily_range_pct[i] = (daily_range[i] / close_vals[i]) * 100
            
            df['Daily_Range'] = daily_range
            df['Daily_Range_Pct'] = daily_range_pct
        
        # === VOLUME METRICS ===
        if 'Volume' in df.columns:
            vol_notna_count = df['Volume'].notna().sum()
            if vol_notna_count > 0 and n >= 20:
                df['Volume_MA_20'] = df['Volume'].rolling(window=20, min_periods=10).mean()
                
                # Volume ratio (safely calculated)
                vol_ma = df['Volume_MA_20'].values
                vol_vals = df['Volume'].values
                vol_ratio = np.full(n, np.nan)
                
                for i in range(n):
                    if not np.isnan(vol_ma[i]) and vol_ma[i] > 0:
                        vol_ratio[i] = vol_vals[i] / vol_ma[i]
                
                df['Volume_Ratio'] = vol_ratio
        
        return df
    
    def get_stock_list(self) -> List[str]:
        """Get list of all available stock files"""
        
        if not os.path.exists(CONFIG.data_folder):
            return []
        
        csv_files = [
            f for f in os.listdir(CONFIG.data_folder) 
            if f.lower().endswith('.csv')
        ]
        
        # Extract stock names (remove .csv extension)
        stock_names = [os.path.splitext(f)[0] for f in csv_files]
        
        return sorted(stock_names)
    
    def load_all_stocks(self, show_progress: bool = True) -> Dict[str, pd.DataFrame]:
        """Load all available stock data files"""
        
        stock_list = self.get_stock_list()
        total = len(stock_list)
        
        if total == 0:
            logger.warning(f"No CSV files found in {CONFIG.data_folder}")
            return {}
        
        logger.info(f"Loading {total} stock files...")
        
        for i, stock_name in enumerate(stock_list, 1):
            if show_progress:
                logger.progress(i, total, stock_name)
            
            self.load_stock(stock_name)
        
        logger.info(
            f"Loaded {self.load_stats['successful']}/{self.load_stats['attempted']} stocks "
            f"({self.load_stats['failed']} failed)"
        )
        
        return self.loaded_stocks
    
    def get_quality_report(self, stock_name: str) -> Optional[Dict]:
        """Get data quality report for a stock"""
        return self.quality_reports.get(stock_name)
    
    def get_all_quality_reports(self) -> Dict[str, Dict]:
        """Get all data quality reports"""
        return self.quality_reports
    
    def get_failed_stocks(self) -> Dict[str, str]:
        """Get dictionary of failed stocks with error messages"""
        return self.failed_stocks
    
    def get_load_stats(self) -> Dict:
        """Get loading statistics"""
        return self.load_stats.copy()
    
    def filter_by_quality(self, min_quality: DataQuality = DataQuality.MINIMAL) -> Dict[str, pd.DataFrame]:
        """Filter loaded stocks by minimum data quality"""
        
        quality_order = [
            DataQuality.INSUFFICIENT,
            DataQuality.MINIMAL,
            DataQuality.LIMITED,
            DataQuality.FAIR,
            DataQuality.GOOD,
            DataQuality.EXCELLENT
        ]
        
        min_index = quality_order.index(min_quality)
        
        filtered = {}
        for stock_name, df in self.loaded_stocks.items():
            quality = self.quality_reports.get(stock_name, {})
            stock_quality = quality.get('quality_level', DataQuality.INSUFFICIENT)
            
            if quality_order.index(stock_quality) >= min_index:
                filtered[stock_name] = df
        
        return filtered
    
    def get_summary(self) -> Dict:
        """Get summary of all loaded data"""
        
        summary = {
            'total_files': len(self.get_stock_list()),
            'loaded': len(self.loaded_stocks),
            'failed': len(self.failed_stocks),
            'stats': self.load_stats.copy(),
            'quality_distribution': {},
            'avg_data_days': 0,
            'total_data_points': 0
        }
        
        # Quality distribution
        for stock_name, quality in self.quality_reports.items():
            level = str(quality.get('quality_level', 'Unknown'))
            summary['quality_distribution'][level] = \
                summary['quality_distribution'].get(level, 0) + 1
        
        # Data statistics
        data_days = []
        for df in self.loaded_stocks.values():
            data_days.append(len(df))
            summary['total_data_points'] += len(df)
        
        if data_days:
            summary['avg_data_days'] = np.mean(data_days)
            summary['min_data_days'] = min(data_days)
            summary['max_data_days'] = max(data_days)
        
        return summary

# =============================================================================
# CREATE GLOBAL DATA LOADER INSTANCE
# =============================================================================

data_loader = DataLoader()

# =============================================================================
# TECHNICAL INDICATORS
# =============================================================================

class TechnicalIndicators:
    """
    Comprehensive technical indicator calculations.
    All methods are designed to handle varying data lengths
    and return safe values when calculation isn't possible.
    
    Indicators included:
    - RSI (Relative Strength Index)
    - MACD (Moving Average Convergence Divergence)
    - Bollinger Bands
    - ATR (Average True Range)
    - Stochastic Oscillator
    - Williams %R
    - OBV (On-Balance Volume)
    - ADX (Average Directional Index)
    - Support/Resistance Levels
    - Trend Strength
    """
    
    # =========================================================================
    # RSI - RELATIVE STRENGTH INDEX
    # =========================================================================
    
    @staticmethod
    def calculate_rsi(prices: pd.Series, 
                      period: int = None) -> pd.Series:
        """
        Calculate Relative Strength Index.
        
        RSI = 100 - (100 / (1 + RS))
        RS = Average Gain / Average Loss
        
        Args:
            prices: Series of closing prices
            period: RSI period (default from CONFIG)
            
        Returns:
            Series with RSI values (0-100)
        """
        if period is None:
            period = CONFIG.rsi_period
        
        if len(prices) < period + 1:
            return pd.Series(index=prices.index, dtype=float)
        
        # Calculate price changes
        delta = prices.diff()
        
        # Separate gains and losses
        gains = delta.copy()
        losses = delta.copy()
        gains[gains < 0] = 0
        losses[losses > 0] = 0
        losses = abs(losses)
        
        # Calculate average gains and losses (Wilder's smoothing)
        avg_gain = gains.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        avg_loss = losses.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        
        # Calculate RS and RSI
        rs = avg_gain / avg_loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))
        
        # Handle edge cases
        rsi = rsi.fillna(50)  # Neutral RSI when undefined
        rsi = rsi.clip(0, 100)
        
        return rsi
    
    @staticmethod
    def get_rsi_signal(rsi_value: float) -> SignalStrength:
        """
        Interpret RSI value as a trading signal.
        
        Args:
            rsi_value: Current RSI value
            
        Returns:
            SignalStrength enum
        """
        if pd.isna(rsi_value):
            return SignalStrength.NEUTRAL
        
        if rsi_value >= 80:
            return SignalStrength.STRONG_BEARISH  # Extremely overbought
        elif rsi_value >= CONFIG.rsi_overbought:
            return SignalStrength.BEARISH  # Overbought
        elif rsi_value <= 20:
            return SignalStrength.STRONG_BULLISH  # Extremely oversold
        elif rsi_value <= CONFIG.rsi_oversold:
            return SignalStrength.BULLISH  # Oversold
        else:
            return SignalStrength.NEUTRAL
    
    # =========================================================================
    # MACD - MOVING AVERAGE CONVERGENCE DIVERGENCE
    # =========================================================================
    
    @staticmethod
    def calculate_macd(prices: pd.Series,
                       fast_period: int = None,
                       slow_period: int = None,
                       signal_period: int = None) -> Dict[str, pd.Series]:
        """
        Calculate MACD indicator.
        
        MACD Line = EMA(fast) - EMA(slow)
        Signal Line = EMA(MACD Line)
        Histogram = MACD Line - Signal Line
        
        Args:
            prices: Series of closing prices
            fast_period: Fast EMA period (default: 12)
            slow_period: Slow EMA period (default: 26)
            signal_period: Signal line period (default: 9)
            
        Returns:
            Dictionary with 'macd', 'signal', 'histogram' Series
        """
        if fast_period is None:
            fast_period = CONFIG.macd_fast
        if slow_period is None:
            slow_period = CONFIG.macd_slow
        if signal_period is None:
            signal_period = CONFIG.macd_signal
        
        min_required = slow_period + signal_period
        
        result = {
            'macd': pd.Series(index=prices.index, dtype=float),
            'signal': pd.Series(index=prices.index, dtype=float),
            'histogram': pd.Series(index=prices.index, dtype=float)
        }
        
        if len(prices) < min_required:
            return result
        
        # Calculate EMAs
        ema_fast = prices.ewm(span=fast_period, adjust=False).mean()
        ema_slow = prices.ewm(span=slow_period, adjust=False).mean()
        
        # Calculate MACD line
        macd_line = ema_fast - ema_slow
        
        # Calculate signal line
        signal_line = macd_line.ewm(span=signal_period, adjust=False).mean()
        
        # Calculate histogram
        histogram = macd_line - signal_line
        
        result['macd'] = macd_line
        result['signal'] = signal_line
        result['histogram'] = histogram
        
        return result
    
    @staticmethod
    def get_macd_signal(macd: float, signal: float, 
                        histogram: float, prev_histogram: float = None) -> SignalStrength:
        """
        Interpret MACD values as a trading signal.
        
        Args:
            macd: Current MACD value
            signal: Current signal line value
            histogram: Current histogram value
            prev_histogram: Previous histogram value for crossover detection
            
        Returns:
            SignalStrength enum
        """
        if pd.isna(macd) or pd.isna(signal):
            return SignalStrength.NEUTRAL
        
        # Check for crossovers
        if prev_histogram is not None and not pd.isna(prev_histogram):
            # Bullish crossover (histogram crosses above zero)
            if prev_histogram < 0 and histogram > 0:
                return SignalStrength.STRONG_BULLISH
            # Bearish crossover (histogram crosses below zero)
            elif prev_histogram > 0 and histogram < 0:
                return SignalStrength.STRONG_BEARISH
        
        # General signal based on position
        if macd > signal and histogram > 0:
            return SignalStrength.BULLISH
        elif macd < signal and histogram < 0:
            return SignalStrength.BEARISH
        else:
            return SignalStrength.NEUTRAL
    
    # =========================================================================
    # BOLLINGER BANDS
    # =========================================================================
    
    @staticmethod
    def calculate_bollinger_bands(prices: pd.Series,
                                   period: int = None,
                                   std_dev: float = None) -> Dict[str, pd.Series]:
        """
        Calculate Bollinger Bands.
        
        Middle Band = SMA(period)
        Upper Band = Middle Band + (std_dev * Standard Deviation)
        Lower Band = Middle Band - (std_dev * Standard Deviation)
        
        Args:
            prices: Series of closing prices
            period: Moving average period (default: 20)
            std_dev: Standard deviation multiplier (default: 2.0)
            
        Returns:
            Dictionary with 'upper', 'middle', 'lower', 'bandwidth', 'percent_b' Series
        """
        if period is None:
            period = CONFIG.bollinger_period
        if std_dev is None:
            std_dev = CONFIG.bollinger_std
        
        result = {
            'upper': pd.Series(index=prices.index, dtype=float),
            'middle': pd.Series(index=prices.index, dtype=float),
            'lower': pd.Series(index=prices.index, dtype=float),
            'bandwidth': pd.Series(index=prices.index, dtype=float),
            'percent_b': pd.Series(index=prices.index, dtype=float)
        }
        
        if len(prices) < period:
            return result
        
        # Calculate middle band (SMA)
        middle = prices.rolling(window=period).mean()
        
        # Calculate standard deviation
        std = prices.rolling(window=period).std()
        
        # Calculate upper and lower bands
        upper = middle + (std_dev * std)
        lower = middle - (std_dev * std)
        
        # Calculate bandwidth (volatility measure)
        bandwidth = ((upper - lower) / middle) * 100
        
        # Calculate %B (position within bands)
        # %B = (Price - Lower Band) / (Upper Band - Lower Band)
        band_range = upper - lower
        percent_b = (prices - lower) / band_range.replace(0, np.nan)
        
        result['upper'] = upper
        result['middle'] = middle
        result['lower'] = lower
        result['bandwidth'] = bandwidth
        result['percent_b'] = percent_b
        
        return result
    
    @staticmethod
    def get_bollinger_signal(price: float, upper: float, 
                              lower: float, percent_b: float) -> SignalStrength:
        """
        Interpret Bollinger Bands position as a trading signal.
        
        Args:
            price: Current price
            upper: Upper band value
            lower: Lower band value
            percent_b: %B value
            
        Returns:
            SignalStrength enum
        """
        if pd.isna(percent_b):
            return SignalStrength.NEUTRAL
        
        if percent_b > 1.0:
            # Price above upper band - overbought
            return SignalStrength.BEARISH
        elif percent_b < 0.0:
            # Price below lower band - oversold
            return SignalStrength.BULLISH
        elif percent_b > 0.8:
            # Approaching upper band
            return SignalStrength.BEARISH
        elif percent_b < 0.2:
            # Approaching lower band
            return SignalStrength.BULLISH
        else:
            return SignalStrength.NEUTRAL
    
    # =========================================================================
    # ATR - AVERAGE TRUE RANGE
    # =========================================================================
    
    @staticmethod
    def calculate_atr(high: pd.Series, low: pd.Series, 
                      close: pd.Series, period: int = None) -> pd.Series:
        """
        Calculate Average True Range.
        
        True Range = max(High-Low, abs(High-PrevClose), abs(Low-PrevClose))
        ATR = EMA(True Range, period)
        
        Args:
            high: Series of high prices
            low: Series of low prices
            close: Series of closing prices
            period: ATR period (default: 14)
            
        Returns:
            Series with ATR values
        """
        if period is None:
            period = CONFIG.atr_period
        
        if len(close) < period + 1:
            return pd.Series(index=close.index, dtype=float)
        
        # Calculate True Range
        prev_close = close.shift(1)
        
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Calculate ATR (Wilder's smoothing)
        atr = true_range.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
        
        return atr
    
    @staticmethod
    def calculate_atr_percent(atr: pd.Series, close: pd.Series) -> pd.Series:
        """Calculate ATR as percentage of price"""
        return (atr / close) * 100
    
    # =========================================================================
    # STOCHASTIC OSCILLATOR
    # =========================================================================
    
    @staticmethod
    def calculate_stochastic(high: pd.Series, low: pd.Series, 
                              close: pd.Series,
                              k_period: int = None,
                              d_period: int = None) -> Dict[str, pd.Series]:
        """
        Calculate Stochastic Oscillator.
        
        %K = (Close - Lowest Low) / (Highest High - Lowest Low) * 100
        %D = SMA(%K, d_period)
        
        Args:
            high: Series of high prices
            low: Series of low prices
            close: Series of closing prices
            k_period: %K period (default: 14)
            d_period: %D period (default: 3)
            
        Returns:
            Dictionary with 'k' and 'd' Series
        """
        if k_period is None:
            k_period = CONFIG.stochastic_k_period
        if d_period is None:
            d_period = CONFIG.stochastic_d_period
        
        result = {
            'k': pd.Series(index=close.index, dtype=float),
            'd': pd.Series(index=close.index, dtype=float)
        }
        
        if len(close) < k_period:
            return result
        
        # Calculate %K
        lowest_low = low.rolling(window=k_period).min()
        highest_high = high.rolling(window=k_period).max()
        
        range_hl = highest_high - lowest_low
        
        stoch_k = ((close - lowest_low) / range_hl.replace(0, np.nan)) * 100
        stoch_k = stoch_k.fillna(50)  # Neutral when undefined
        
        # Calculate %D (smoothed %K)
        stoch_d = stoch_k.rolling(window=d_period).mean()
        
        result['k'] = stoch_k.clip(0, 100)
        result['d'] = stoch_d.clip(0, 100)
        
        return result
    
    @staticmethod
    def get_stochastic_signal(k: float, d: float, 
                               prev_k: float = None, 
                               prev_d: float = None) -> SignalStrength:
        """
        Interpret Stochastic values as a trading signal.
        
        Args:
            k: Current %K value
            d: Current %D value
            prev_k: Previous %K value for crossover detection
            prev_d: Previous %D value for crossover detection
            
        Returns:
            SignalStrength enum
        """
        if pd.isna(k) or pd.isna(d):
            return SignalStrength.NEUTRAL
        
        # Check for crossovers
        if prev_k is not None and prev_d is not None:
            if not pd.isna(prev_k) and not pd.isna(prev_d):
                # Bullish crossover in oversold territory
                if prev_k < prev_d and k > d and k < 30:
                    return SignalStrength.STRONG_BULLISH
                # Bearish crossover in overbought territory
                elif prev_k > prev_d and k < d and k > 70:
                    return SignalStrength.STRONG_BEARISH
        
        # General signal based on levels
        if k >= CONFIG.stochastic_overbought and d >= CONFIG.stochastic_overbought:
            return SignalStrength.BEARISH
        elif k <= CONFIG.stochastic_oversold and d <= CONFIG.stochastic_oversold:
            return SignalStrength.BULLISH
        else:
            return SignalStrength.NEUTRAL
    
    # =========================================================================
    # WILLIAMS %R
    # =========================================================================
    
    @staticmethod
    def calculate_williams_r(high: pd.Series, low: pd.Series,
                              close: pd.Series, 
                              period: int = None) -> pd.Series:
        """
        Calculate Williams %R.
        
        %R = (Highest High - Close) / (Highest High - Lowest Low) * -100
        
        Note: Williams %R ranges from -100 to 0
        
        Args:
            high: Series of high prices
            low: Series of low prices
            close: Series of closing prices
            period: Period for calculation (default: 14)
            
        Returns:
            Series with Williams %R values (-100 to 0)
        """
        if period is None:
            period = CONFIG.williams_period
        
        if len(close) < period:
            return pd.Series(index=close.index, dtype=float)
        
        # Calculate highest high and lowest low
        highest_high = high.rolling(window=period).max()
        lowest_low = low.rolling(window=period).min()
        
        range_hl = highest_high - lowest_low
        
        # Calculate Williams %R
        williams_r = ((highest_high - close) / range_hl.replace(0, np.nan)) * -100
        williams_r = williams_r.fillna(-50)  # Neutral when undefined
        
        return williams_r.clip(-100, 0)
    
    @staticmethod
    def get_williams_r_signal(williams_r: float) -> SignalStrength:
        """
        Interpret Williams %R as a trading signal.
        
        Args:
            williams_r: Current Williams %R value (-100 to 0)
            
        Returns:
            SignalStrength enum
        """
        if pd.isna(williams_r):
            return SignalStrength.NEUTRAL
        
        if williams_r >= -20:
            return SignalStrength.BEARISH  # Overbought
        elif williams_r <= -80:
            return SignalStrength.BULLISH  # Oversold
        else:
            return SignalStrength.NEUTRAL
    
    # =========================================================================
    # OBV - ON-BALANCE VOLUME
    # =========================================================================
    
    @staticmethod
    def calculate_obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """
        Calculate On-Balance Volume.
        
        OBV adds volume on up days and subtracts on down days.
        
        Args:
            close: Series of closing prices
            volume: Series of volume data
            
        Returns:
            Series with OBV values
        """
        if len(close) < 2 or len(volume) < 2:
            return pd.Series(index=close.index, dtype=float)
        
        # Get price direction
        price_change = close.diff()
        
        # Calculate OBV
        obv = pd.Series(index=close.index, dtype=float)
        obv.iloc[0] = volume.iloc[0]
        
        for i in range(1, len(close)):
            if pd.isna(price_change.iloc[i]) or pd.isna(volume.iloc[i]):
                obv.iloc[i] = obv.iloc[i-1]
            elif price_change.iloc[i] > 0:
                obv.iloc[i] = obv.iloc[i-1] + volume.iloc[i]
            elif price_change.iloc[i] < 0:
                obv.iloc[i] = obv.iloc[i-1] - volume.iloc[i]
            else:
                obv.iloc[i] = obv.iloc[i-1]
        
        return obv
    
    @staticmethod
    def calculate_obv_signal(obv: pd.Series, period: int = 20) -> pd.Series:
        """Calculate OBV signal line (SMA of OBV)"""
        if len(obv) < period:
            return pd.Series(index=obv.index, dtype=float)
        return obv.rolling(window=period).mean()
    
    @staticmethod
    def get_obv_signal(obv: float, obv_ma: float, 
                       price_trend: Trend) -> SignalStrength:
        """
        Interpret OBV as a trading signal.
        
        Bullish: OBV rising with price, or OBV rising before price
        Bearish: OBV falling with price, or OBV falling before price
        Divergence: OBV and price moving in opposite directions
        
        Args:
            obv: Current OBV value
            obv_ma: OBV moving average
            price_trend: Current price trend
            
        Returns:
            SignalStrength enum
        """
        if pd.isna(obv) or pd.isna(obv_ma):
            return SignalStrength.NEUTRAL
        
        obv_rising = obv > obv_ma
        
        # Confirm trend
        if obv_rising and price_trend in [Trend.UP, Trend.STRONG_UP]:
            return SignalStrength.BULLISH
        elif not obv_rising and price_trend in [Trend.DOWN, Trend.STRONG_DOWN]:
            return SignalStrength.BEARISH
        # Divergence signals
        elif obv_rising and price_trend in [Trend.DOWN, Trend.STRONG_DOWN]:
            return SignalStrength.BULLISH  # Bullish divergence
        elif not obv_rising and price_trend in [Trend.UP, Trend.STRONG_UP]:
            return SignalStrength.BEARISH  # Bearish divergence
        else:
            return SignalStrength.NEUTRAL
    
    # =========================================================================
    # ADX - AVERAGE DIRECTIONAL INDEX
    # =========================================================================
    
    @staticmethod
    def calculate_adx(high: pd.Series, low: pd.Series, 
                      close: pd.Series, period: int = None) -> Dict[str, pd.Series]:
        """
        Calculate Average Directional Index and Directional Movement.
        
        ADX measures trend strength (not direction)
        +DI measures upward movement
        -DI measures downward movement
        
        Args:
            high: Series of high prices
            low: Series of low prices
            close: Series of closing prices
            period: ADX period (default: 14)
            
        Returns:
            Dictionary with 'adx', 'plus_di', 'minus_di' Series
        """
        if period is None:
            period = CONFIG.adx_period
        
        result = {
            'adx': pd.Series(index=close.index, dtype=float),
            'plus_di': pd.Series(index=close.index, dtype=float),
            'minus_di': pd.Series(index=close.index, dtype=float)
        }
        
        if len(close) < period * 2:
            return result
        
        # Calculate True Range
        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # Calculate Directional Movement
        plus_dm = high.diff()
        minus_dm = -low.diff()
        
        # Only keep positive values where appropriate
        plus_dm = np.where(
            (plus_dm > minus_dm) & (plus_dm > 0),
            plus_dm,
            0
        )
        minus_dm = np.where(
            (minus_dm > plus_dm) & (minus_dm > 0),
            minus_dm,
            0
        )
        
        plus_dm = pd.Series(plus_dm, index=high.index)
        minus_dm = pd.Series(minus_dm, index=high.index)
        
        # Smooth using Wilder's method
        alpha = 1 / period
        
        tr_smooth = true_range.ewm(alpha=alpha, min_periods=period, adjust=False).mean()
        plus_dm_smooth = plus_dm.ewm(alpha=alpha, min_periods=period, adjust=False).mean()
        minus_dm_smooth = minus_dm.ewm(alpha=alpha, min_periods=period, adjust=False).mean()
        
        # Calculate +DI and -DI
        plus_di = (plus_dm_smooth / tr_smooth.replace(0, np.nan)) * 100
        minus_di = (minus_dm_smooth / tr_smooth.replace(0, np.nan)) * 100
        
        # Calculate DX
        di_sum = plus_di + minus_di
        di_diff = abs(plus_di - minus_di)
        dx = (di_diff / di_sum.replace(0, np.nan)) * 100
        
        # Calculate ADX (smoothed DX)
        adx = dx.ewm(alpha=alpha, min_periods=period, adjust=False).mean()
        
        result['adx'] = adx.fillna(0)
        result['plus_di'] = plus_di.fillna(0)
        result['minus_di'] = minus_di.fillna(0)
        
        return result
    
    @staticmethod
    def get_adx_signal(adx: float, plus_di: float, 
                       minus_di: float) -> Tuple[SignalStrength, str]:
        """
        Interpret ADX and DI values as trading signals.
        
        Args:
            adx: Current ADX value
            plus_di: Current +DI value
            minus_di: Current -DI value
            
        Returns:
            Tuple of (SignalStrength, trend_description)
        """
        if pd.isna(adx) or pd.isna(plus_di) or pd.isna(minus_di):
            return SignalStrength.NEUTRAL, "No trend data"
        
        # Determine trend strength
        if adx >= 50:
            strength = "Very Strong"
        elif adx >= CONFIG.adx_strong_trend:
            strength = "Strong"
        elif adx >= 20:
            strength = "Moderate"
        else:
            strength = "Weak"
        
        # Determine direction
        if plus_di > minus_di:
            direction = "Uptrend"
            if adx >= CONFIG.adx_strong_trend:
                signal = SignalStrength.BULLISH
            else:
                signal = SignalStrength.NEUTRAL
        elif minus_di > plus_di:
            direction = "Downtrend"
            if adx >= CONFIG.adx_strong_trend:
                signal = SignalStrength.BEARISH
            else:
                signal = SignalStrength.NEUTRAL
        else:
            direction = "Neutral"
            signal = SignalStrength.NEUTRAL
        
        description = f"{strength} {direction}"
        
        return signal, description
    
    # =========================================================================
    # TREND DETECTION
    # =========================================================================
    
    @staticmethod
    def detect_trend(prices: pd.Series, 
                     short_period: int = 10,
                     medium_period: int = 20,
                     long_period: int = 50) -> Trend:
        """
        Detect overall price trend using multiple moving averages.
        
        Args:
            prices: Series of closing prices
            short_period: Short-term MA period
            medium_period: Medium-term MA period
            long_period: Long-term MA period
            
        Returns:
            Trend enum
        """
        n = len(prices)
        
        if n < short_period:
            # Very limited data - use simple comparison
            if n >= 5:
                recent = prices.iloc[-5:].mean()
                older = prices.iloc[:5].mean() if n >= 10 else prices.iloc[0]
                if recent > older * 1.05:
                    return Trend.UP
                elif recent < older * 0.95:
                    return Trend.DOWN
            return Trend.NEUTRAL
        
        current_price = prices.iloc[-1]
        
        # Calculate available MAs
        ma_short = prices.rolling(window=min(short_period, n)).mean().iloc[-1]
        
        if n >= medium_period:
            ma_medium = prices.rolling(window=medium_period).mean().iloc[-1]
        else:
            ma_medium = ma_short
        
        if n >= long_period:
            ma_long = prices.rolling(window=long_period).mean().iloc[-1]
        else:
            ma_long = ma_medium
        
        # Score the trend
        score = 0
        
        # Price vs MAs
        if current_price > ma_short:
            score += 1
        else:
            score -= 1
        
        if current_price > ma_medium:
            score += 1
        else:
            score -= 1
        
        if current_price > ma_long:
            score += 1
        else:
            score -= 1
        
        # MA alignment
        if ma_short > ma_medium:
            score += 1
        else:
            score -= 1
        
        if ma_medium > ma_long:
            score += 1
        else:
            score -= 1
        
        # Determine trend
        if score >= 4:
            return Trend.STRONG_UP
        elif score >= 2:
            return Trend.UP
        elif score <= -4:
            return Trend.STRONG_DOWN
        elif score <= -2:
            return Trend.DOWN
        else:
            return Trend.NEUTRAL
    
    # =========================================================================
    # SUPPORT AND RESISTANCE
    # =========================================================================
    
    @staticmethod
    def find_support_resistance(high: pd.Series, low: pd.Series, 
                                 close: pd.Series,
                                 window: int = 10,
                                 num_levels: int = 3) -> Dict[str, List[float]]:
        """
        Find support and resistance levels using local extrema.
        
        Args:
            high: Series of high prices
            low: Series of low prices
            close: Series of closing prices
            window: Window for finding local extrema
            num_levels: Number of levels to return
            
        Returns:
            Dictionary with 'support' and 'resistance' lists
        """
        result = {
            'support': [],
            'resistance': [],
            'current_price': close.iloc[-1] if len(close) > 0 else 0
        }
        
        if len(close) < window * 2:
            return result
        
        current_price = close.iloc[-1]
        
        # Method 1: Local minima for support, local maxima for resistance
        if SCIPY_AVAILABLE:
            try:
                # Find local minima (support)
                local_min_idx = argrelextrema(
                    low.values, 
                    np.less_equal, 
                    order=window
                )[0]
                
                # Find local maxima (resistance)
                local_max_idx = argrelextrema(
                    high.values, 
                    np.greater_equal, 
                    order=window
                )[0]
                
                supports = low.iloc[local_min_idx].tolist()
                resistances = high.iloc[local_max_idx].tolist()
                
            except Exception:
                supports = []
                resistances = []
        else:
            # Simple method without scipy
            supports = []
            resistances = []
            
            for i in range(window, len(low) - window):
                # Check for local minimum
                if low.iloc[i] == low.iloc[i-window:i+window+1].min():
                    supports.append(low.iloc[i])
                
                # Check for local maximum
                if high.iloc[i] == high.iloc[i-window:i+window+1].max():
                    resistances.append(high.iloc[i])
        
        # Filter and sort levels
        # Support: levels below current price
        supports = [s for s in supports if s < current_price * 0.99]
        supports = sorted(set(supports), reverse=True)[:num_levels]
        
        # Resistance: levels above current price
        resistances = [r for r in resistances if r > current_price * 1.01]
        resistances = sorted(set(resistances))[:num_levels]
        
        # Add recent high/low as additional levels
        recent_low = low.iloc[-20:].min() if len(low) >= 20 else low.min()
        recent_high = high.iloc[-20:].max() if len(high) >= 20 else high.max()
        
        if recent_low < current_price and recent_low not in supports:
            supports.append(recent_low)
            supports = sorted(supports, reverse=True)[:num_levels]
        
        if recent_high > current_price and recent_high not in resistances:
            resistances.append(recent_high)
            resistances = sorted(resistances)[:num_levels]
        
        result['support'] = supports
        result['resistance'] = resistances
        
        return result
    
    # =========================================================================
    # MARKET REGIME DETECTION
    # =========================================================================
    
    @staticmethod
    def detect_market_regime(returns: pd.Series, 
                              prices: pd.Series,
                              volatility_period: int = 20) -> MarketRegime:
        """
        Detect current market regime based on trend and volatility.
        
        Args:
            returns: Series of returns
            prices: Series of closing prices
            volatility_period: Period for volatility calculation
            
        Returns:
            MarketRegime enum
        """
        if len(returns) < volatility_period:
            return MarketRegime.RANGING
        
        # Calculate volatility
        current_vol = returns.iloc[-volatility_period:].std() * np.sqrt(252)
        historical_vol = returns.std() * np.sqrt(252)
        
        # Determine if high or low volatility
        high_vol = current_vol > historical_vol
        
        # Determine trend
        trend = TechnicalIndicators.detect_trend(prices)
        
        # Classify regime
        if trend in [Trend.STRONG_UP, Trend.UP]:
            if high_vol:
                return MarketRegime.HIGH_VOLATILITY_BULL
            else:
                return MarketRegime.LOW_VOLATILITY_BULL
        elif trend in [Trend.STRONG_DOWN, Trend.DOWN]:
            if high_vol:
                return MarketRegime.HIGH_VOLATILITY_BEAR
            else:
                return MarketRegime.LOW_VOLATILITY_BEAR
        else:
            return MarketRegime.RANGING
    
    # =========================================================================
    # COMPOSITE INDICATOR CALCULATION
    # =========================================================================
    
    @staticmethod
    def calculate_all_indicators(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Calculate all available technical indicators for a stock.
        Adapts based on available data and columns.
        
        Args:
            df: DataFrame with stock data
            
        Returns:
            Dictionary with all calculated indicators
        """
        result = {
            'calculated': [],
            'skipped': [],
            'indicators': {}
        }
        
        if df is None or len(df) == 0:
            return result
        
        n = len(df)
        has_ohlc = all(col in df.columns for col in ['Open', 'High', 'Low', 'Close'])
        has_volume = 'Volume' in df.columns and df['Volume'].notna().any()
        
        close = df['Close']
        
        # === RSI ===
        if n >= CONFIG.rsi_period + 1:
            try:
                rsi = TechnicalIndicators.calculate_rsi(close)
                result['indicators']['rsi'] = rsi
                result['indicators']['rsi_current'] = rsi.iloc[-1]
                result['indicators']['rsi_signal'] = TechnicalIndicators.get_rsi_signal(rsi.iloc[-1])
                result['calculated'].append('RSI')
            except Exception as e:
                result['skipped'].append(f'RSI: {e}')
        else:
            result['skipped'].append('RSI: Insufficient data')
        
        # === MACD ===
        min_macd = CONFIG.macd_slow + CONFIG.macd_signal
        if n >= min_macd:
            try:
                macd = TechnicalIndicators.calculate_macd(close)
                result['indicators']['macd'] = macd['macd']
                result['indicators']['macd_signal'] = macd['signal']
                result['indicators']['macd_histogram'] = macd['histogram']
                result['indicators']['macd_current'] = macd['macd'].iloc[-1]
                result['indicators']['macd_signal_current'] = macd['signal'].iloc[-1]
                
                prev_hist = macd['histogram'].iloc[-2] if n > min_macd else None
                result['indicators']['macd_trading_signal'] = TechnicalIndicators.get_macd_signal(
                    macd['macd'].iloc[-1],
                    macd['signal'].iloc[-1],
                    macd['histogram'].iloc[-1],
                    prev_hist
                )
                result['calculated'].append('MACD')
            except Exception as e:
                result['skipped'].append(f'MACD: {e}')
        else:
            result['skipped'].append('MACD: Insufficient data')
        
        # === BOLLINGER BANDS ===
        if n >= CONFIG.bollinger_period:
            try:
                bb = TechnicalIndicators.calculate_bollinger_bands(close)
                result['indicators']['bb_upper'] = bb['upper']
                result['indicators']['bb_middle'] = bb['middle']
                result['indicators']['bb_lower'] = bb['lower']
                result['indicators']['bb_bandwidth'] = bb['bandwidth']
                result['indicators']['bb_percent_b'] = bb['percent_b']
                result['indicators']['bb_signal'] = TechnicalIndicators.get_bollinger_signal(
                    close.iloc[-1],
                    bb['upper'].iloc[-1],
                    bb['lower'].iloc[-1],
                    bb['percent_b'].iloc[-1]
                )
                result['calculated'].append('Bollinger Bands')
            except Exception as e:
                result['skipped'].append(f'Bollinger: {e}')
        else:
            result['skipped'].append('Bollinger: Insufficient data')
        
        # === ATR (requires OHLC) ===
        if has_ohlc and n >= CONFIG.atr_period + 1:
            try:
                atr = TechnicalIndicators.calculate_atr(
                    df['High'], df['Low'], close
                )
                result['indicators']['atr'] = atr
                result['indicators']['atr_current'] = atr.iloc[-1]
                result['indicators']['atr_percent'] = TechnicalIndicators.calculate_atr_percent(
                    atr, close
                )
                result['indicators']['atr_percent_current'] = (atr.iloc[-1] / close.iloc[-1]) * 100
                result['calculated'].append('ATR')
            except Exception as e:
                result['skipped'].append(f'ATR: {e}')
        else:
            result['skipped'].append('ATR: Requires OHLC data')
        
        # === STOCHASTIC (requires OHLC) ===
        if has_ohlc and n >= CONFIG.stochastic_k_period:
            try:
                stoch = TechnicalIndicators.calculate_stochastic(
                    df['High'], df['Low'], close
                )
                result['indicators']['stoch_k'] = stoch['k']
                result['indicators']['stoch_d'] = stoch['d']
                result['indicators']['stoch_k_current'] = stoch['k'].iloc[-1]
                result['indicators']['stoch_d_current'] = stoch['d'].iloc[-1]
                
                prev_k = stoch['k'].iloc[-2] if n > CONFIG.stochastic_k_period else None
                prev_d = stoch['d'].iloc[-2] if n > CONFIG.stochastic_k_period else None
                result['indicators']['stoch_signal'] = TechnicalIndicators.get_stochastic_signal(
                    stoch['k'].iloc[-1],
                    stoch['d'].iloc[-1],
                    prev_k,
                    prev_d
                )
                result['calculated'].append('Stochastic')
            except Exception as e:
                result['skipped'].append(f'Stochastic: {e}')
        else:
            result['skipped'].append('Stochastic: Requires OHLC data')
        
        # === WILLIAMS %R (requires OHLC) ===
        if has_ohlc and n >= CONFIG.williams_period:
            try:
                williams = TechnicalIndicators.calculate_williams_r(
                    df['High'], df['Low'], close
                )
                result['indicators']['williams_r'] = williams
                result['indicators']['williams_r_current'] = williams.iloc[-1]
                result['indicators']['williams_r_signal'] = TechnicalIndicators.get_williams_r_signal(
                    williams.iloc[-1]
                )
                result['calculated'].append('Williams %R')
            except Exception as e:
                result['skipped'].append(f'Williams %R: {e}')
        else:
            result['skipped'].append('Williams %R: Requires OHLC data')
        
        # === OBV (requires Volume) ===
        if has_volume and n >= 20:
            try:
                obv = TechnicalIndicators.calculate_obv(close, df['Volume'])
                obv_ma = TechnicalIndicators.calculate_obv_signal(obv)
                result['indicators']['obv'] = obv
                result['indicators']['obv_ma'] = obv_ma
                result['indicators']['obv_current'] = obv.iloc[-1]
                result['calculated'].append('OBV')
            except Exception as e:
                result['skipped'].append(f'OBV: {e}')
        else:
            result['skipped'].append('OBV: Requires volume data')
        
        # === ADX (requires OHLC) ===
        if has_ohlc and n >= CONFIG.adx_period * 2:
            try:
                adx = TechnicalIndicators.calculate_adx(
                    df['High'], df['Low'], close
                )
                result['indicators']['adx'] = adx['adx']
                result['indicators']['plus_di'] = adx['plus_di']
                result['indicators']['minus_di'] = adx['minus_di']
                result['indicators']['adx_current'] = adx['adx'].iloc[-1]
                result['indicators']['plus_di_current'] = adx['plus_di'].iloc[-1]
                result['indicators']['minus_di_current'] = adx['minus_di'].iloc[-1]
                
                adx_signal, adx_desc = TechnicalIndicators.get_adx_signal(
                    adx['adx'].iloc[-1],
                    adx['plus_di'].iloc[-1],
                    adx['minus_di'].iloc[-1]
                )
                result['indicators']['adx_signal'] = adx_signal
                result['indicators']['adx_description'] = adx_desc
                result['calculated'].append('ADX')
            except Exception as e:
                result['skipped'].append(f'ADX: {e}')
        else:
            result['skipped'].append('ADX: Insufficient data or requires OHLC')
        
        # === TREND ===
        try:
            trend = TechnicalIndicators.detect_trend(close)
            result['indicators']['trend'] = trend
            result['calculated'].append('Trend')
        except Exception as e:
            result['skipped'].append(f'Trend: {e}')
        
        # === SUPPORT/RESISTANCE (requires OHLC) ===
        if has_ohlc and n >= 30:
            try:
                sr = TechnicalIndicators.find_support_resistance(
                    df['High'], df['Low'], close
                )
                result['indicators']['support_levels'] = sr['support']
                result['indicators']['resistance_levels'] = sr['resistance']
                result['calculated'].append('Support/Resistance')
            except Exception as e:
                result['skipped'].append(f'Support/Resistance: {e}')
        else:
            result['skipped'].append('Support/Resistance: Insufficient data')
        
        # === MARKET REGIME ===
        if 'Returns' in df.columns and n >= 30:
            try:
                regime = TechnicalIndicators.detect_market_regime(
                    df['Returns'], close
                )
                result['indicators']['market_regime'] = regime
                result['calculated'].append('Market Regime')
            except Exception as e:
                result['skipped'].append(f'Market Regime: {e}')
        
        return result
    
# =============================================================================
# VOLATILITY ANALYSIS
# =============================================================================

class VolatilityAnalyzer:
    """
    Comprehensive volatility analysis including:
    - Historical volatility
    - Realized volatility
    - Volatility regimes
    - Volatility forecasting
    """
    
    @staticmethod
    def calculate_historical_volatility(returns: pd.Series, 
                                         window: int = 20,
                                         annualize: bool = True) -> pd.Series:
        """
        Calculate rolling historical volatility.
        
        Args:
            returns: Series of returns
            window: Rolling window size
            annualize: If True, annualize the volatility
            
        Returns:
            Series of volatility values
        """
        if len(returns) < window:
            return pd.Series(index=returns.index, dtype=float)
        
        vol = returns.rolling(window=window).std()
        
        if annualize:
            vol = vol * np.sqrt(CONFIG.trading_days_per_year)
        
        return vol
    
    @staticmethod
    def calculate_volatility_metrics(returns: pd.Series) -> Dict[str, float]:
        """
        Calculate comprehensive volatility metrics.
        
        Args:
            returns: Series of returns
            
        Returns:
            Dictionary with volatility metrics
        """
        result = {
            'daily_volatility': 0.0,
            'annual_volatility': 0.0,
            'weekly_volatility': 0.0,
            'monthly_volatility': 0.0,
            'upside_volatility': 0.0,
            'downside_volatility': 0.0,
            'volatility_skew': 0.0,
            'current_vs_historical': 0.0,
            'volatility_regime': 'NORMAL'
        }
        
        returns = returns.dropna()
        
        if len(returns) < 10:
            return result
        
        # Basic volatility
        daily_vol = returns.std()
        result['daily_volatility'] = daily_vol * 100
        result['annual_volatility'] = daily_vol * np.sqrt(252) * 100
        result['weekly_volatility'] = daily_vol * np.sqrt(5) * 100
        result['monthly_volatility'] = daily_vol * np.sqrt(21) * 100
        
        # Upside vs downside volatility
        positive_returns = returns[returns > 0]
        negative_returns = returns[returns < 0]
        
        if len(positive_returns) > 1:
            result['upside_volatility'] = positive_returns.std() * np.sqrt(252) * 100
        
        if len(negative_returns) > 1:
            result['downside_volatility'] = negative_returns.std() * np.sqrt(252) * 100
        
        # Volatility skew (ratio of downside to upside volatility)
        if result['upside_volatility'] > 0:
            result['volatility_skew'] = result['downside_volatility'] / result['upside_volatility']
        
        # Current vs historical volatility
        if len(returns) >= 40:
            recent_vol = returns.iloc[-20:].std()
            historical_vol = returns.iloc[:-20].std()
            
            if historical_vol > 0:
                result['current_vs_historical'] = (recent_vol / historical_vol - 1) * 100
        
        # Volatility regime classification
        annual_vol = result['annual_volatility']
        if annual_vol > 100:
            result['volatility_regime'] = 'EXTREME'
        elif annual_vol > 60:
            result['volatility_regime'] = 'HIGH'
        elif annual_vol > 30:
            result['volatility_regime'] = 'NORMAL'
        else:
            result['volatility_regime'] = 'LOW'
        
        return result
    
    @staticmethod
    def calculate_volatility_percentile(returns: pd.Series, 
                                         window: int = 20) -> float:
        """
        Calculate where current volatility ranks historically.
        
        Args:
            returns: Series of returns
            window: Window for current volatility
            
        Returns:
            Percentile (0-100) of current volatility
        """
        if len(returns) < window * 2:
            return 50.0  # Default to median
        
        # Calculate rolling volatility
        rolling_vol = returns.rolling(window=window).std()
        rolling_vol = rolling_vol.dropna()
        
        if len(rolling_vol) < 2:
            return 50.0
        
        current_vol = rolling_vol.iloc[-1]
        
        # Calculate percentile
        percentile = (rolling_vol < current_vol).sum() / len(rolling_vol) * 100
        
        return percentile
    
    @staticmethod
    def detect_volatility_clusters(returns: pd.Series, 
                                    threshold: float = 2.0) -> Dict[str, Any]:
        """
        Detect periods of clustered high volatility.
        
        Args:
            returns: Series of returns
            threshold: Standard deviation threshold for high volatility
            
        Returns:
            Dictionary with cluster information
        """
        result = {
            'is_high_vol_period': False,
            'cluster_count': 0,
            'current_cluster_length': 0,
            'avg_cluster_length': 0,
            'high_vol_days': 0
        }
        
        if len(returns) < 20:
            return result
        
        # Identify high volatility days
        vol_threshold = returns.std() * threshold
        high_vol = (abs(returns) > vol_threshold)
        
        result['high_vol_days'] = high_vol.sum()
        
        # Count clusters
        clusters = []
        current_cluster = 0
        
        for is_high in high_vol:
            if is_high:
                current_cluster += 1
            else:
                if current_cluster > 0:
                    clusters.append(current_cluster)
                current_cluster = 0
        
        if current_cluster > 0:
            clusters.append(current_cluster)
            result['is_high_vol_period'] = True
            result['current_cluster_length'] = current_cluster
        
        result['cluster_count'] = len(clusters)
        
        if clusters:
            result['avg_cluster_length'] = np.mean(clusters)
        
        return result


# =============================================================================
# RISK METRICS
# =============================================================================

class RiskAnalyzer:
    """
    Comprehensive risk analysis including:
    - Value at Risk (VaR)
    - Conditional VaR (CVaR/Expected Shortfall)
    - Sharpe Ratio
    - Sortino Ratio
    - Maximum Drawdown
    - Calmar Ratio
    - Beta and Alpha (if benchmark provided)
    """
    
    @staticmethod
    def calculate_var(returns: pd.Series, 
                      confidence_level: float = None,
                      method: str = 'historical') -> Dict[str, float]:
        """
        Calculate Value at Risk.
        
        Args:
            returns: Series of returns
            confidence_level: Confidence level (default from CONFIG)
            method: 'historical' or 'parametric'
            
        Returns:
            Dictionary with VaR metrics
        """
        if confidence_level is None:
            confidence_level = CONFIG.confidence_level
        
        result = {
            'var_1d': 0.0,
            'var_1d_pct': 0.0,
            'var_5d': 0.0,
            'var_10d': 0.0,
            'var_method': method
        }
        
        returns = returns.dropna()
        
        if len(returns) < 20:
            return result
        
        alpha = 1 - confidence_level
        
        if method == 'historical':
            # Historical VaR
            var_1d = np.percentile(returns, alpha * 100)
        else:
            # Parametric VaR (assuming normal distribution)
            if SCIPY_AVAILABLE:
                z_score = stats.norm.ppf(alpha)
            else:
                # Approximate z-score for common confidence levels
                z_scores = {0.99: -2.326, 0.95: -1.645, 0.90: -1.282}
                z_score = z_scores.get(confidence_level, -1.645)
            
            var_1d = returns.mean() + z_score * returns.std()
        
        result['var_1d'] = var_1d
        result['var_1d_pct'] = var_1d * 100
        
        # Multi-day VaR (square root of time scaling)
        result['var_5d'] = var_1d * np.sqrt(5) * 100
        result['var_10d'] = var_1d * np.sqrt(10) * 100
        
        return result
    
    @staticmethod
    def calculate_cvar(returns: pd.Series, 
                       confidence_level: float = None) -> Dict[str, float]:
        """
        Calculate Conditional VaR (Expected Shortfall).
        
        CVaR is the expected loss given that the loss exceeds VaR.
        
        Args:
            returns: Series of returns
            confidence_level: Confidence level (default from CONFIG)
            
        Returns:
            Dictionary with CVaR metrics
        """
        if confidence_level is None:
            confidence_level = CONFIG.confidence_level
        
        result = {
            'cvar_1d': 0.0,
            'cvar_1d_pct': 0.0,
            'cvar_5d': 0.0
        }
        
        returns = returns.dropna()
        
        if len(returns) < 20:
            return result
        
        alpha = 1 - confidence_level
        
        # Calculate VaR threshold
        var_threshold = np.percentile(returns, alpha * 100)
        
        # CVaR is the mean of returns below VaR
        tail_returns = returns[returns <= var_threshold]
        
        if len(tail_returns) > 0:
            cvar = tail_returns.mean()
        else:
            cvar = var_threshold
        
        result['cvar_1d'] = cvar
        result['cvar_1d_pct'] = cvar * 100
        result['cvar_5d'] = cvar * np.sqrt(5) * 100
        
        return result
    
    @staticmethod
    def calculate_sharpe_ratio(returns: pd.Series, 
                                risk_free_rate: float = 0.0) -> float:
        """
        Calculate Sharpe Ratio.
        
        Sharpe = (Return - Risk-Free Rate) / Standard Deviation
        
        Args:
            returns: Series of returns
            risk_free_rate: Annual risk-free rate (default: 0%)
            
        Returns:
            Annualized Sharpe Ratio
        """
        returns = returns.dropna()
        
        if len(returns) < 20 or returns.std() == 0:
            return 0.0
        
        # Convert annual risk-free rate to daily
        daily_rf = risk_free_rate / CONFIG.trading_days_per_year
        
        excess_returns = returns - daily_rf
        
        sharpe = (excess_returns.mean() / excess_returns.std()) * np.sqrt(CONFIG.trading_days_per_year)
        
        return sharpe
    
    @staticmethod
    def calculate_sortino_ratio(returns: pd.Series, 
                                 risk_free_rate: float = 0.0,
                                 target_return: float = 0.0) -> float:
        """
        Calculate Sortino Ratio.
        
        Sortino = (Return - Target) / Downside Deviation
        
        Unlike Sharpe, Sortino only penalizes downside volatility.
        
        Args:
            returns: Series of returns
            risk_free_rate: Annual risk-free rate
            target_return: Target return (typically 0)
            
        Returns:
            Annualized Sortino Ratio
        """
        returns = returns.dropna()
        
        if len(returns) < 20:
            return 0.0
        
        # Calculate downside returns
        downside_returns = returns[returns < target_return]
        
        if len(downside_returns) < 2:
            return 0.0  # Not enough downside data
        
        downside_std = downside_returns.std()
        
        if downside_std == 0:
            return 0.0
        
        # Convert to daily rate
        daily_rf = risk_free_rate / CONFIG.trading_days_per_year
        
        excess_return = returns.mean() - daily_rf
        
        sortino = (excess_return / downside_std) * np.sqrt(CONFIG.trading_days_per_year)
        
        return sortino
    
    @staticmethod
    def calculate_max_drawdown(prices: pd.Series) -> Dict[str, Any]:
        """
        Calculate Maximum Drawdown and related metrics.
        
        Args:
            prices: Series of prices
            
        Returns:
            Dictionary with drawdown metrics
        """
        result = {
            'max_drawdown': 0.0,
            'max_drawdown_pct': 0.0,
            'max_drawdown_duration': 0,
            'current_drawdown': 0.0,
            'current_drawdown_pct': 0.0,
            'recovery_time': 0,
            'peak_date': None,
            'trough_date': None,
            'drawdown_series': None
        }
        
        if len(prices) < 2:
            return result
        
        prices = prices.dropna()
        
        # Calculate running maximum
        running_max = prices.cummax()
        
        # Calculate drawdown series
        drawdown = (prices - running_max) / running_max
        drawdown_pct = drawdown * 100
        
        result['drawdown_series'] = drawdown_pct
        
        # Maximum drawdown
        result['max_drawdown'] = drawdown.min()
        result['max_drawdown_pct'] = drawdown_pct.min()
        
        # Current drawdown
        result['current_drawdown'] = drawdown.iloc[-1]
        result['current_drawdown_pct'] = drawdown_pct.iloc[-1]
        
        # Find peak and trough
        max_dd_idx = drawdown.idxmin()
        result['trough_date'] = max_dd_idx
        
        # Peak is the running max at the trough
        if hasattr(max_dd_idx, 'strftime'):
            peak_idx = running_max.loc[:max_dd_idx].idxmax()
            result['peak_date'] = peak_idx
            
            # Calculate duration
            if 'Date' in prices.index.names or isinstance(prices.index, pd.DatetimeIndex):
                try:
                    duration = (max_dd_idx - peak_idx).days
                    result['max_drawdown_duration'] = duration
                except:
                    # Fall back to counting periods
                    peak_pos = prices.index.get_loc(peak_idx)
                    trough_pos = prices.index.get_loc(max_dd_idx)
                    result['max_drawdown_duration'] = trough_pos - peak_pos
        
        # Calculate average recovery time
        result['avg_recovery_time'] = RiskAnalyzer._calculate_avg_recovery_time(drawdown)
        
        return result
    
    @staticmethod
    def _calculate_avg_recovery_time(drawdown: pd.Series) -> float:
        """Calculate average time to recover from drawdowns"""
        
        in_drawdown = False
        drawdown_start = 0
        recovery_times = []
        
        for i, dd in enumerate(drawdown):
            if dd < -0.05 and not in_drawdown:  # Start of significant drawdown
                in_drawdown = True
                drawdown_start = i
            elif dd >= 0 and in_drawdown:  # Recovery
                recovery_times.append(i - drawdown_start)
                in_drawdown = False
        
        if recovery_times:
            return np.mean(recovery_times)
        return 0.0
    
    @staticmethod
    def calculate_calmar_ratio(returns: pd.Series, 
                                prices: pd.Series) -> float:
        """
        Calculate Calmar Ratio.
        
        Calmar = Annual Return / Maximum Drawdown
        
        Args:
            returns: Series of returns
            prices: Series of prices
            
        Returns:
            Calmar Ratio
        """
        if len(returns) < 20:
            return 0.0
        
        # Calculate annual return
        annual_return = returns.mean() * CONFIG.trading_days_per_year
        
        # Calculate max drawdown
        dd_metrics = RiskAnalyzer.calculate_max_drawdown(prices)
        max_dd = abs(dd_metrics['max_drawdown'])
        
        if max_dd == 0:
            return 0.0
        
        return annual_return / max_dd
    
    @staticmethod
    def calculate_all_risk_metrics(returns: pd.Series, 
                                    prices: pd.Series) -> Dict[str, Any]:
        """
        Calculate all risk metrics for a stock.
        
        Args:
            returns: Series of returns
            prices: Series of prices
            
        Returns:
            Dictionary with all risk metrics
        """
        result = {
            'has_sufficient_data': False,
            'var': {},
            'cvar': {},
            'sharpe_ratio': 0.0,
            'sortino_ratio': 0.0,
            'calmar_ratio': 0.0,
            'max_drawdown': {},
            'risk_rating': 'UNKNOWN'
        }
        
        returns = returns.dropna()
        
        if len(returns) < 20:
            return result
        
        result['has_sufficient_data'] = True
        
        # VaR
        result['var'] = RiskAnalyzer.calculate_var(returns)
        
        # CVaR
        result['cvar'] = RiskAnalyzer.calculate_cvar(returns)
        
        # Sharpe Ratio
        result['sharpe_ratio'] = RiskAnalyzer.calculate_sharpe_ratio(returns)
        
        # Sortino Ratio
        result['sortino_ratio'] = RiskAnalyzer.calculate_sortino_ratio(returns)
        
        # Calmar Ratio
        result['calmar_ratio'] = RiskAnalyzer.calculate_calmar_ratio(returns, prices)
        
        # Max Drawdown
        result['max_drawdown'] = RiskAnalyzer.calculate_max_drawdown(prices)
        
        # Risk Rating
        result['risk_rating'] = RiskAnalyzer._calculate_risk_rating(result)
        
        return result
    
    @staticmethod
    def _calculate_risk_rating(metrics: Dict) -> str:
        """Calculate overall risk rating based on metrics"""
        
        score = 0
        
        # VaR contribution (lower is better)
        var_pct = abs(metrics.get('var', {}).get('var_1d_pct', 5))
        if var_pct > 5:
            score += 3
        elif var_pct > 3:
            score += 2
        elif var_pct > 1.5:
            score += 1
        
        # Max drawdown contribution
        max_dd = abs(metrics.get('max_drawdown', {}).get('max_drawdown_pct', 30))
        if max_dd > 50:
            score += 3
        elif max_dd > 30:
            score += 2
        elif max_dd > 15:
            score += 1
        
        # Sharpe contribution (higher is better, so inverse)
        sharpe = metrics.get('sharpe_ratio', 0)
        if sharpe < 0:
            score += 2
        elif sharpe < 0.5:
            score += 1
        
        # Rating based on score
        if score >= 6:
            return 'VERY HIGH'
        elif score >= 4:
            return 'HIGH'
        elif score >= 2:
            return 'MODERATE'
        else:
            return 'LOW'


# =============================================================================
# MONTE CARLO SIMULATION
# =============================================================================

class MonteCarloSimulator:
    """
    Enhanced Monte Carlo simulation for price projections.
    
    Features:
    - Multiple simulation methods
    - Regime-aware simulations
    - Bootstrap resampling
    - Confidence intervals
    - Target probability calculation
    """
    
    def __init__(self, returns: pd.Series, current_price: float):
        """
        Initialize simulator with historical returns.
        
        Args:
            returns: Series of historical returns
            current_price: Current stock price
        """
        self.returns = returns.dropna()
        self.current_price = current_price
        self.simulations = None
        self.stats = {}
    
    def run_simulation(self, 
                       num_simulations: int = None,
                       num_days: int = None,
                       method: str = 'bootstrap') -> Dict[str, Any]:
        """
        Run Monte Carlo simulation.
        
        Args:
            num_simulations: Number of simulation paths
            num_days: Number of days to simulate
            method: 'bootstrap', 'parametric', or 'regime'
            
        Returns:
            Dictionary with simulation results
        """
        if num_simulations is None:
            num_simulations = CONFIG.monte_carlo_simulations
        
        if num_days is None:
            num_days = CONFIG.trading_days_per_year  # 1 year
        
        result = {
            'success': False,
            'method': method,
            'num_simulations': num_simulations,
            'num_days': num_days,
            'current_price': self.current_price,
            'final_prices': None,
            'paths': None,
            'statistics': {}
        }
        
        if len(self.returns) < CONFIG.min_data_days:
            result['error'] = 'Insufficient data for simulation'
            return result
        
        try:
            if method == 'bootstrap':
                paths = self._bootstrap_simulation(num_simulations, num_days)
            elif method == 'parametric':
                paths = self._parametric_simulation(num_simulations, num_days)
            elif method == 'regime':
                paths = self._regime_simulation(num_simulations, num_days)
            else:
                paths = self._bootstrap_simulation(num_simulations, num_days)
            
            self.simulations = paths
            final_prices = paths[:, -1]
            
            result['success'] = True
            result['final_prices'] = final_prices
            result['paths'] = paths
            result['statistics'] = self._calculate_statistics(final_prices, num_days)
            
            self.stats = result['statistics']
            
        except Exception as e:
            result['error'] = str(e)
        
        return result
    
    def _bootstrap_simulation(self, num_sims: int, num_days: int) -> np.ndarray:
        """
        Bootstrap simulation using resampled historical returns.
        
        This method preserves the actual distribution of returns
        including fat tails and skewness.
        """
        paths = np.zeros((num_sims, num_days + 1))
        paths[:, 0] = self.current_price
        
        returns_array = self.returns.values
        
        for sim in range(num_sims):
            # Resample returns with replacement
            sampled_returns = np.random.choice(returns_array, size=num_days, replace=True)
            
            # Add small momentum effect for more realistic behavior
            momentum = 0
            for day in range(num_days):
                # Adjust return with momentum
                adj_return = sampled_returns[day] + momentum * 0.1
                momentum = momentum * 0.9 + sampled_returns[day] * 0.1
                
                # Calculate new price
                paths[sim, day + 1] = paths[sim, day] * (1 + adj_return)
                
                # Ensure price stays positive
                if paths[sim, day + 1] <= 0:
                    paths[sim, day + 1] = 0.01
        
        return paths
    
    def _parametric_simulation(self, num_sims: int, num_days: int) -> np.ndarray:
        """
        Parametric simulation assuming normal distribution.
        
        This method uses the mean and standard deviation of returns
        to generate random normal returns.
        """
        paths = np.zeros((num_sims, num_days + 1))
        paths[:, 0] = self.current_price
        
        mean_return = self.returns.mean()
        std_return = self.returns.std()
        
        for sim in range(num_sims):
            random_returns = np.random.normal(mean_return, std_return, num_days)
            
            for day in range(num_days):
                paths[sim, day + 1] = paths[sim, day] * (1 + random_returns[day])
                
                if paths[sim, day + 1] <= 0:
                    paths[sim, day + 1] = 0.01
        
        return paths
    
    def _regime_simulation(self, num_sims: int, num_days: int) -> np.ndarray:
        """
        Regime-switching simulation.
        
        Simulates with different parameters for high/low volatility regimes.
        """
        paths = np.zeros((num_sims, num_days + 1))
        paths[:, 0] = self.current_price
        
        # Calculate regime parameters
        volatility = self.returns.rolling(window=20).std()
        median_vol = volatility.median()
        
        high_vol_returns = self.returns[volatility > median_vol].dropna()
        low_vol_returns = self.returns[volatility <= median_vol].dropna()
        
        # If not enough data in either regime, fall back to bootstrap
        if len(high_vol_returns) < 10 or len(low_vol_returns) < 10:
            return self._bootstrap_simulation(num_sims, num_days)
        
        # Transition probabilities (simplified)
        p_stay_high = 0.8  # Probability of staying in high vol
        p_stay_low = 0.85  # Probability of staying in low vol
        
        for sim in range(num_sims):
            # Start with random regime
            in_high_vol = np.random.random() > 0.5
            
            for day in range(num_days):
                # Sample from appropriate regime
                if in_high_vol:
                    ret = np.random.choice(high_vol_returns.values)
                    # Transition probability
                    in_high_vol = np.random.random() < p_stay_high
                else:
                    ret = np.random.choice(low_vol_returns.values)
                    in_high_vol = np.random.random() > p_stay_low
                
                paths[sim, day + 1] = paths[sim, day] * (1 + ret)
                
                if paths[sim, day + 1] <= 0:
                    paths[sim, day + 1] = 0.01
        
        return paths
    
    def _calculate_statistics(self, final_prices: np.ndarray, 
                               num_days: int) -> Dict[str, float]:
        """Calculate statistics from simulation results"""
        
        stats = {}
        
        # Basic statistics
        stats['mean_price'] = float(np.mean(final_prices))
        stats['median_price'] = float(np.median(final_prices))
        stats['std_price'] = float(np.std(final_prices))
        stats['min_price'] = float(np.min(final_prices))
        stats['max_price'] = float(np.max(final_prices))
        
        # Percentiles
        stats['percentile_5'] = float(np.percentile(final_prices, 5))
        stats['percentile_25'] = float(np.percentile(final_prices, 25))
        stats['percentile_75'] = float(np.percentile(final_prices, 75))
        stats['percentile_95'] = float(np.percentile(final_prices, 95))
        
        # Return statistics
        returns_from_simulation = (final_prices / self.current_price - 1) * 100
        stats['mean_return_pct'] = float(np.mean(returns_from_simulation))
        stats['median_return_pct'] = float(np.median(returns_from_simulation))
        
        # Probability of positive return
        stats['prob_positive_return'] = float((final_prices > self.current_price).sum() / len(final_prices) * 100)
        
        # Probability of loss
        stats['prob_loss'] = float((final_prices < self.current_price).sum() / len(final_prices) * 100)
        
        # Probability of significant loss (>20%)
        stats['prob_loss_20pct'] = float((final_prices < self.current_price * 0.8).sum() / len(final_prices) * 100)
        
        # Probability of significant gain (>50%)
        stats['prob_gain_50pct'] = float((final_prices > self.current_price * 1.5).sum() / len(final_prices) * 100)
        
        # Target multiplier probabilities
        for mult in [1.5, 2.0, 3.0, 5.0, 10.0]:
            target = self.current_price * mult
            prob = (final_prices >= target).sum() / len(final_prices) * 100
            stats[f'prob_{mult}x'] = float(prob)
        
        # Risk-adjusted metrics
        if stats['std_price'] > 0:
            stats['coefficient_of_variation'] = stats['std_price'] / stats['mean_price']
        else:
            stats['coefficient_of_variation'] = 0
        
        return stats
    
    def calculate_target_probability(self, target_multiplier: float = None) -> Dict[str, float]:
        """
        Calculate probability of reaching a specific target.
        
        Args:
            target_multiplier: Target multiplier (e.g., 5.0 for 5x)
            
        Returns:
            Dictionary with target probability metrics
        """
        if target_multiplier is None:
            target_multiplier = CONFIG.target_multiplier
        
        result = {
            'target_multiplier': target_multiplier,
            'target_price': self.current_price * target_multiplier,
            'probability': 0.0,
            'expected_time': 0,
            'required_monthly_return': 0.0
        }
        
        if self.simulations is None:
            # Run simulation if not already done
            sim_result = self.run_simulation()
            if not sim_result.get('success'):
                return result
        
        final_prices = self.simulations[:, -1]
        target_price = result['target_price']
        
        # Calculate probability
        result['probability'] = (final_prices >= target_price).sum() / len(final_prices) * 100
        
        # Calculate average time to reach target (for paths that do reach it)
        times_to_target = []
        for path in self.simulations:
            reached_indices = np.where(path >= target_price)[0]
            if len(reached_indices) > 0:
                times_to_target.append(reached_indices[0])
        
        if times_to_target:
            result['expected_time'] = np.mean(times_to_target)
        
        # Calculate required monthly return
        # target_multiplier = (1 + monthly_return) ^ 12
        result['required_monthly_return'] = (target_multiplier ** (1/12) - 1) * 100
        
        return result
    
    def get_confidence_interval(self, confidence: float = 0.95) -> Dict[str, float]:
        """
        Get confidence interval for final price.
        
        Args:
            confidence: Confidence level (e.g., 0.95 for 95%)
            
        Returns:
            Dictionary with confidence interval bounds
        """
        if self.simulations is None:
            self.run_simulation()
        
        if self.simulations is None:
            return {'lower': 0, 'upper': 0, 'confidence': confidence}
        
        final_prices = self.simulations[:, -1]
        
        alpha = (1 - confidence) / 2
        lower = np.percentile(final_prices, alpha * 100)
        upper = np.percentile(final_prices, (1 - alpha) * 100)
        
        return {
            'lower': float(lower),
            'upper': float(upper),
            'confidence': confidence
        }


# =============================================================================
# GROWTH POTENTIAL ANALYZER
# =============================================================================

class GrowthAnalyzer:
    """
    Analyze growth potential and characteristics.
    """
    
    @staticmethod
    def analyze_growth_potential(df: pd.DataFrame) -> Dict[str, Any]:
        """
        Comprehensive growth potential analysis.
        
        Args:
            df: DataFrame with stock data
            
        Returns:
            Dictionary with growth metrics
        """
        result = {
            'has_data': False,
            'big_move_analysis': {},
            'momentum_analysis': {},
            'recovery_analysis': {},
            'growth_rating': 'UNKNOWN',
            'growth_score': 0
        }
        
        if df is None or len(df) < CONFIG.min_data_days:
            return result
        
        if 'Returns' not in df.columns or 'Close' not in df.columns:
            return result
        
        result['has_data'] = True
        
        returns = df['Returns'].dropna()
        prices = df['Close']
        
        # Big move analysis
        result['big_move_analysis'] = GrowthAnalyzer._analyze_big_moves(returns)
        
        # Momentum analysis
        result['momentum_analysis'] = GrowthAnalyzer._analyze_momentum(prices, returns)
        
        # Recovery analysis
        result['recovery_analysis'] = GrowthAnalyzer._analyze_recovery(prices)
        
        # Calculate growth score and rating
        result['growth_score'] = GrowthAnalyzer._calculate_growth_score(result)
        result['growth_rating'] = GrowthAnalyzer._get_growth_rating(result['growth_score'])
        
        return result
    
    @staticmethod
    def _analyze_big_moves(returns: pd.Series) -> Dict[str, Any]:
        """Analyze frequency and magnitude of big moves"""
        
        analysis = {
            'big_up_days': 0,
            'big_down_days': 0,
            'very_big_up_days': 0,
            'very_big_down_days': 0,
            'up_down_ratio': 0,
            'avg_big_up': 0,
            'avg_big_down': 0,
            'max_single_day_gain': 0,
            'max_single_day_loss': 0
        }
        
        if len(returns) < 10:
            return analysis
        
        # Define thresholds
        big_move = 0.05      # 5%
        very_big_move = 0.10  # 10%
        
        big_up = returns[returns > big_move]
        big_down = returns[returns < -big_move]
        very_big_up = returns[returns > very_big_move]
        very_big_down = returns[returns < -very_big_move]
        
        analysis['big_up_days'] = len(big_up)
        analysis['big_down_days'] = len(big_down)
        analysis['very_big_up_days'] = len(very_big_up)
        analysis['very_big_down_days'] = len(very_big_down)
        
        # Up/Down ratio
        if analysis['big_down_days'] > 0:
            analysis['up_down_ratio'] = analysis['big_up_days'] / analysis['big_down_days']
        else:
            analysis['up_down_ratio'] = analysis['big_up_days'] if analysis['big_up_days'] > 0 else 1.0
        
        # Average big moves
        if len(big_up) > 0:
            analysis['avg_big_up'] = big_up.mean() * 100
        if len(big_down) > 0:
            analysis['avg_big_down'] = big_down.mean() * 100
        
        # Max moves
        analysis['max_single_day_gain'] = returns.max() * 100
        analysis['max_single_day_loss'] = returns.min() * 100
        
        return analysis
    
    @staticmethod
    def _analyze_momentum(prices: pd.Series, returns: pd.Series) -> Dict[str, float]:
        """Analyze price momentum"""
        
        analysis = {
            'momentum_1w': 0,
            'momentum_1m': 0,
            'momentum_3m': 0,
            'momentum_6m': 0,
            'momentum_1y': 0,
            'avg_momentum': 0,
            'momentum_consistency': 0
        }
        
        n = len(prices)
        current = prices.iloc[-1]
        
        # Weekly momentum
        if n >= 5:
            analysis['momentum_1w'] = safe_pct_change(current, prices.iloc[-5])
        
        # Monthly momentum
        if n >= 21:
            analysis['momentum_1m'] = safe_pct_change(current, prices.iloc[-21])
        
        # 3-month momentum
        if n >= 63:
            analysis['momentum_3m'] = safe_pct_change(current, prices.iloc[-63])
        
        # 6-month momentum
        if n >= 126:
            analysis['momentum_6m'] = safe_pct_change(current, prices.iloc[-126])
        
        # 1-year momentum
        if n >= 252:
            analysis['momentum_1y'] = safe_pct_change(current, prices.iloc[-252])
        
        # Average momentum (of available periods)
        momenta = [
            analysis['momentum_1w'],
            analysis['momentum_1m'],
            analysis['momentum_3m'],
            analysis['momentum_6m'],
            analysis['momentum_1y']
        ]
        valid_momenta = [m for m in momenta if m != 0]
        if valid_momenta:
            analysis['avg_momentum'] = np.mean(valid_momenta)
        
        # Momentum consistency (how many periods are positive)
        positive_count = sum(1 for m in valid_momenta if m > 0)
        if valid_momenta:
            analysis['momentum_consistency'] = positive_count / len(valid_momenta) * 100
        
        return analysis
    
    @staticmethod
    def _analyze_recovery(prices: pd.Series) -> Dict[str, Any]:
        """Analyze recovery patterns from drawdowns"""
        
        analysis = {
            'avg_recovery_time': 0,
            'max_recovery_time': 0,
            'recovery_success_rate': 0,
            'current_in_drawdown': False,
            'current_drawdown_pct': 0,
            'current_drawdown_days': 0
        }
        
        if len(prices) < 20:
            return analysis
        
        # Calculate drawdown series
        running_max = prices.cummax()
        drawdown = (prices - running_max) / running_max * 100
        
        # Current status
        analysis['current_drawdown_pct'] = drawdown.iloc[-1]
        analysis['current_in_drawdown'] = drawdown.iloc[-1] < -5
        
        if analysis['current_in_drawdown']:
            # Count days in current drawdown
            for i in range(len(drawdown) - 1, -1, -1):
                if drawdown.iloc[i] >= 0:
                    analysis['current_drawdown_days'] = len(drawdown) - 1 - i
                    break
        
        # Analyze historical recoveries
        in_dd = False
        dd_start = 0
        recovery_times = []
        total_drawdowns = 0
        successful_recoveries = 0
        
        for i, dd in enumerate(drawdown):
            if dd < -10 and not in_dd:  # Significant drawdown
                in_dd = True
                dd_start = i
                total_drawdowns += 1
            elif dd >= 0 and in_dd:  # Recovery
                recovery_times.append(i - dd_start)
                successful_recoveries += 1
                in_dd = False
        
        if recovery_times:
            analysis['avg_recovery_time'] = np.mean(recovery_times)
            analysis['max_recovery_time'] = max(recovery_times)
        
        if total_drawdowns > 0:
            analysis['recovery_success_rate'] = successful_recoveries / total_drawdowns * 100
        
        return analysis
    
    @staticmethod
    def _calculate_growth_score(analysis: Dict) -> float:
        """Calculate overall growth score (0-100)"""
        
        score = 0
        
        # Big move analysis contribution (0-30)
        big_moves = analysis.get('big_move_analysis', {})
        up_down_ratio = big_moves.get('up_down_ratio', 1)
        
        if up_down_ratio >= 2.0:
            score += 30
        elif up_down_ratio >= 1.5:
            score += 25
        elif up_down_ratio >= 1.2:
            score += 20
        elif up_down_ratio >= 1.0:
            score += 15
        else:
            score += 5
        
        # Momentum contribution (0-40)
        momentum = analysis.get('momentum_analysis', {})
        avg_momentum = momentum.get('avg_momentum', 0)
        consistency = momentum.get('momentum_consistency', 50)
        
        # Momentum magnitude
        if avg_momentum > 50:
            score += 20
        elif avg_momentum > 20:
            score += 15
        elif avg_momentum > 0:
            score += 10
        elif avg_momentum > -10:
            score += 5
        
        # Momentum consistency
        if consistency >= 80:
            score += 20
        elif consistency >= 60:
            score += 15
        elif consistency >= 40:
            score += 10
        else:
            score += 5
        
        # Recovery contribution (0-30)
        recovery = analysis.get('recovery_analysis', {})
        recovery_rate = recovery.get('recovery_success_rate', 50)
        
        if recovery_rate >= 80:
            score += 30
        elif recovery_rate >= 60:
            score += 20
        elif recovery_rate >= 40:
            score += 10
        else:
            score += 5
        
        return min(score, 100)
    
    @staticmethod
    def _get_growth_rating(score: float) -> str:
        """Convert growth score to rating"""
        
        if score >= 80:
            return 'EXCELLENT'
        elif score >= 65:
            return 'GOOD'
        elif score >= 50:
            return 'MODERATE'
        elif score >= 35:
            return 'FAIR'
        else:
            return 'POOR'


# =============================================================================
# LIQUIDITY ANALYZER
# =============================================================================

class LiquidityAnalyzer:
    """
    Analyze trading liquidity and volume patterns.
    """
    
    @staticmethod
    def analyze_liquidity(df: pd.DataFrame, 
                          current_price: float) -> Dict[str, Any]:
        """
        Comprehensive liquidity analysis.
        
        Args:
            df: DataFrame with stock data
            current_price: Current stock price
            
        Returns:
            Dictionary with liquidity metrics
        """
        result = {
            'has_volume_data': False,
            'avg_daily_volume': 0,
            'avg_daily_value': 0,
            'volume_trend': 'UNKNOWN',
            'volume_volatility': 0,
            'zero_volume_pct': 0,
            'liquidity_score': 0,
            'liquidity_rating': 'UNKNOWN',
            'volume_spike_days': 0,
            'recent_volume_change': 0
        }
        
        if df is None or 'Volume' not in df.columns:
            return result
        
        volume = df['Volume'].dropna()
        
        if len(volume) < 10:
            return result
        
        result['has_volume_data'] = True
        
        # Basic metrics
        result['avg_daily_volume'] = volume.mean()
        result['avg_daily_value'] = volume.mean() * current_price
        
        # Zero volume days
        result['zero_volume_pct'] = (volume == 0).sum() / len(volume) * 100
        
        # Volume volatility
        if volume.mean() > 0:
            result['volume_volatility'] = volume.std() / volume.mean()
        
        # Volume trend
        if len(volume) >= 40:
            recent_vol = volume.iloc[-20:].mean()
            older_vol = volume.iloc[-40:-20].mean()
            
            if older_vol > 0:
                vol_change = (recent_vol / older_vol - 1) * 100
                result['recent_volume_change'] = vol_change
                
                if vol_change > 50:
                    result['volume_trend'] = 'STRONGLY INCREASING'
                elif vol_change > 20:
                    result['volume_trend'] = 'INCREASING'
                elif vol_change < -50:
                    result['volume_trend'] = 'STRONGLY DECREASING'
                elif vol_change < -20:
                    result['volume_trend'] = 'DECREASING'
                else:
                    result['volume_trend'] = 'STABLE'
        
        # Volume spikes
        if len(volume) >= 20:
            avg_vol = volume.rolling(window=20).mean()
            spike_threshold = avg_vol * CONFIG.volume_spike_threshold
            result['volume_spike_days'] = (volume > spike_threshold).sum()
        
        # Calculate liquidity score
        result['liquidity_score'] = LiquidityAnalyzer._calculate_liquidity_score(result)
        result['liquidity_rating'] = LiquidityAnalyzer._get_liquidity_rating(result['liquidity_score'])
        
        return result
    
    @staticmethod
    def _calculate_liquidity_score(metrics: Dict) -> float:
        """Calculate liquidity score (0-100)"""
        
        score = 0
        
        # Average volume contribution (0-40)
        avg_vol = metrics.get('avg_daily_volume', 0)
        
        if avg_vol >= 1_000_000:
            score += 40
        elif avg_vol >= 500_000:
            score += 35
        elif avg_vol >= 100_000:
            score += 30
        elif avg_vol >= 50_000:
            score += 20
        elif avg_vol >= 10_000:
            score += 10
        else:
            score += 5
        
        # Zero volume penalty (0-20)
        zero_pct = metrics.get('zero_volume_pct', 0)
        
        if zero_pct <= 5:
            score += 20
        elif zero_pct <= 15:
            score += 15
        elif zero_pct <= 30:
            score += 10
        elif zero_pct <= 50:
            score += 5
        # If >50% zero volume, no points
        
        # Volume consistency (0-20)
        vol_volatility = metrics.get('volume_volatility', 2)
        
        if vol_volatility <= 0.5:
            score += 20  # Very consistent
        elif vol_volatility <= 1.0:
            score += 15
        elif vol_volatility <= 1.5:
            score += 10
        elif vol_volatility <= 2.0:
            score += 5
        
        # Volume trend bonus (0-20)
        trend = metrics.get('volume_trend', 'UNKNOWN')
        
        if trend == 'STRONGLY INCREASING':
            score += 20
        elif trend == 'INCREASING':
            score += 15
        elif trend == 'STABLE':
            score += 10
        elif trend == 'DECREASING':
            score += 5
        # STRONGLY DECREASING gets 0
        
        return min(score, 100)
    
    @staticmethod
    def _get_liquidity_rating(score: float) -> str:
        """Convert liquidity score to rating"""
        
        if score >= 80:
            return 'EXCELLENT'
        elif score >= 60:
            return 'GOOD'
        elif score >= 40:
            return 'MODERATE'
        elif score >= 20:
            return 'LOW'
        else:
            return 'VERY LOW'    
        
# =============================================================================
# 5X SCORING ENGINE - MAIN ANALYSIS ENGINE
# =============================================================================

class FiveXScorer:
    """
    Main scoring engine that combines all analysis components
    to calculate the probability and score for 5x returns.
    
    This is the core of the analysis tool that:
    1. Performs adaptive analysis based on data quality
    2. Calculates technical indicators
    3. Analyzes volatility and risk
    4. Runs Monte Carlo simulations
    5. Evaluates growth potential
    6. Assesses liquidity
    7. Generates composite scores and ratings
    8. Creates investment recommendations
    """
    
    def __init__(self):
        """Initialize the scorer"""
        self.results_cache = {}
    
    def analyze_stock(self, stock_name: str, 
                      df: pd.DataFrame,
                      quality_report: Dict = None) -> Optional[Dict]:
        """
        Perform comprehensive analysis on a stock.
        
        Args:
            stock_name: Name of the stock
            df: DataFrame with stock data
            quality_report: Pre-computed quality report (optional)
            
        Returns:
            Dictionary with complete analysis results or None if analysis fails
        """
        
        # === VALIDATION ===
        if df is None or len(df) < CONFIG.min_data_days:
            logger.warning(f"{stock_name}: Insufficient data for analysis")
            return None
        
        if 'Close' not in df.columns:
            logger.error(f"{stock_name}: No Close price column")
            return None
        
        current_price = df['Close'].iloc[-1]
        
        # Price filters
        if current_price > CONFIG.max_price:
            logger.warning(f"{stock_name}: Price {format_currency(current_price)} exceeds maximum")
            return None
        
        if current_price < CONFIG.min_price:
            logger.warning(f"{stock_name}: Price {format_currency(current_price)} below minimum")
            return None
        
        # === DATA QUALITY ASSESSMENT ===
        if quality_report is None:
            quality_report = DataQualityAssessor.assess(df, stock_name)
        
        if not quality_report.get('can_analyze', False):
            logger.warning(f"{stock_name}: Data quality insufficient for analysis")
            return None
        
        analysis_mode = DataQualityAssessor.get_analysis_mode(quality_report)
        
        logger.info(f"{stock_name}: Starting {analysis_mode} analysis...")
        
        # === INITIALIZE RESULTS ===
        results = self._initialize_results(stock_name, df, current_price, quality_report)
        
        try:
            # === PRICE ANALYSIS ===
            results['price_analysis'] = self._analyze_price(df, current_price)
            
            # === TECHNICAL INDICATORS ===
            results['technical_indicators'] = TechnicalIndicators.calculate_all_indicators(df)
            
            # === VOLATILITY ANALYSIS ===
            if 'Returns' in df.columns:
                results['volatility_analysis'] = VolatilityAnalyzer.calculate_volatility_metrics(
                    df['Returns']
                )
            else:
                results['volatility_analysis'] = {}
            
            # === RISK ANALYSIS ===
            if 'Returns' in df.columns:
                results['risk_analysis'] = RiskAnalyzer.calculate_all_risk_metrics(
                    df['Returns'], df['Close']
                )
            else:
                results['risk_analysis'] = {}
            
            # === GROWTH ANALYSIS ===
            results['growth_analysis'] = GrowthAnalyzer.analyze_growth_potential(df)
            
            # === LIQUIDITY ANALYSIS ===
            results['liquidity_analysis'] = LiquidityAnalyzer.analyze_liquidity(df, current_price)
            
            # === MONTE CARLO SIMULATION ===
            results['monte_carlo'] = self._run_monte_carlo(df, current_price, analysis_mode)
            
            # === 5X PROBABILITY ===
            results['target_analysis'] = self._calculate_target_metrics(
                results['monte_carlo'], current_price
            )
            
            # === COMPOSITE SCORING ===
            results['score_components'] = self._calculate_score_components(results)
            results['composite_score'] = self._calculate_composite_score(results['score_components'])
            
            # === RATING ===
            results['rating'] = self._determine_rating(results['composite_score'], results)
            
            # === RECOMMENDATION ===
            results['recommendation'] = self._generate_recommendation(results)
            
            # === TRADING LEVELS ===
            results['trading_levels'] = self._calculate_trading_levels(results)
            
            # Cache and return
            self.results_cache[stock_name] = results
            
            logger.info(
                f"{stock_name}: Analysis complete - "
                f"Score: {results['composite_score']:.1f}, "
                f"Rating: {results['rating']}"
            )
            
            return results
            
        except Exception as e:
            logger.error(f"{stock_name}: Analysis failed - {str(e)}")
            logger.debug(f"{stock_name}: {traceback.format_exc()}")
            return None
    
    def _initialize_results(self, stock_name: str, df: pd.DataFrame,
                            current_price: float, quality_report: Dict) -> Dict:
        """Initialize the results dictionary with basic info"""
        
        return {
            # Basic info
            'stock': stock_name,
            'current_price': current_price,
            'target_price': current_price * CONFIG.target_multiplier,
            'target_multiplier': CONFIG.target_multiplier,
            
            # Data info
            'data_days': len(df),
            'start_date': df['Date'].iloc[0].strftime('%Y-%m-%d') if 'Date' in df.columns else 'Unknown',
            'end_date': df['Date'].iloc[-1].strftime('%Y-%m-%d') if 'Date' in df.columns else 'Unknown',
            'analysis_date': datetime.now().strftime('%Y-%m-%d'),
            'analysis_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            
            # Quality info
            'data_quality': quality_report,
            'quality_level': str(quality_report.get('quality_level', DataQuality.MINIMAL)),
            'quality_score': quality_report.get('quality_score', 0),
            
            # Analysis mode
            'analysis_mode': DataQualityAssessor.get_analysis_mode(quality_report),
            
            # Placeholders for analysis results
            'price_analysis': {},
            'technical_indicators': {},
            'volatility_analysis': {},
            'risk_analysis': {},
            'growth_analysis': {},
            'liquidity_analysis': {},
            'monte_carlo': {},
            'target_analysis': {},
            'score_components': {},
            'composite_score': 0.0,
            'rating': Rating.INSUFFICIENT_DATA,
            'recommendation': '',
            'trading_levels': {}
        }
    
    def _analyze_price(self, df: pd.DataFrame, current_price: float) -> Dict:
        """Analyze price structure and levels"""
        
        analysis = {
            'current_price': current_price,
            'price_52w_high': 0,
            'price_52w_low': 0,
            'price_all_time_high': 0,
            'price_all_time_low': 0,
            'pct_from_52w_high': 0,
            'pct_from_52w_low': 0,
            'avg_price': 0,
            'median_price': 0,
            'price_std': 0,
            'price_range_pct': 0,
            'position_in_range': 0
        }
        
        close = df['Close']
        n = len(close)
        
        # All-time levels
        analysis['price_all_time_high'] = close.max()
        analysis['price_all_time_low'] = close.min()
        
        # 52-week levels (or available data)
        days_52w = min(252, n)
        close_52w = close.iloc[-days_52w:]
        
        analysis['price_52w_high'] = close_52w.max()
        analysis['price_52w_low'] = close_52w.min()
        
        # Percentage from levels
        analysis['pct_from_52w_high'] = safe_pct_change(
            current_price, analysis['price_52w_high']
        )
        analysis['pct_from_52w_low'] = safe_pct_change(
            current_price, analysis['price_52w_low']
        )
        
        # Statistical measures
        analysis['avg_price'] = close.mean()
        analysis['median_price'] = close.median()
        analysis['price_std'] = close.std()
        
        # Price range
        price_range = analysis['price_52w_high'] - analysis['price_52w_low']
        analysis['price_range_pct'] = safe_divide(
            price_range, analysis['price_52w_low']
        ) * 100
        
        # Position in range (0 = at low, 100 = at high)
        if price_range > 0:
            analysis['position_in_range'] = (
                (current_price - analysis['price_52w_low']) / price_range
            ) * 100
        else:
            analysis['position_in_range'] = 50
        
        return analysis
    
    def _run_monte_carlo(self, df: pd.DataFrame, current_price: float,
                         analysis_mode: str) -> Dict:
        """Run Monte Carlo simulation based on analysis mode"""
        
        result = {
            'success': False,
            'method': 'bootstrap',
            'statistics': {}
        }
        
        if 'Returns' not in df.columns:
            return result
        
        returns = df['Returns'].dropna()
        
        if len(returns) < CONFIG.min_data_days:
            return result
        
        # Determine simulation parameters based on analysis mode
        if analysis_mode == 'full':
            num_simulations = CONFIG.monte_carlo_simulations
            method = 'regime'
        elif analysis_mode == 'standard':
            num_simulations = CONFIG.monte_carlo_simulations
            method = 'bootstrap'
        elif analysis_mode == 'limited':
            num_simulations = min(1000, CONFIG.monte_carlo_simulations)
            method = 'bootstrap'
        else:  # minimal
            num_simulations = 500
            method = 'parametric'
        
        try:
            simulator = MonteCarloSimulator(returns, current_price)
            result = simulator.run_simulation(
                num_simulations=num_simulations,
                num_days=CONFIG.trading_days_per_year,
                method=method
            )
            
            if result.get('success'):
                # Calculate target probability
                target_prob = simulator.calculate_target_probability(CONFIG.target_multiplier)
                result['target_probability'] = target_prob
                
                # Get confidence intervals
                result['confidence_interval_95'] = simulator.get_confidence_interval(0.95)
                result['confidence_interval_90'] = simulator.get_confidence_interval(0.90)
            
        except Exception as e:
            logger.warning(f"Monte Carlo simulation failed: {e}")
        
        return result
    
    def _calculate_target_metrics(self, monte_carlo: Dict, 
                                   current_price: float) -> Dict:
        """Calculate metrics related to the 5x target"""
        
        metrics = {
            'target_multiplier': CONFIG.target_multiplier,
            'target_price': current_price * CONFIG.target_multiplier,
            'probability_5x': 0.0,
            'probability_2x': 0.0,
            'probability_3x': 0.0,
            'probability_10x': 0.0,
            'probability_positive': 0.0,
            'probability_loss_20pct': 0.0,
            'expected_price': current_price,
            'median_price': current_price,
            'best_case_price': current_price,
            'worst_case_price': current_price,
            'expected_return_pct': 0.0,
            'required_monthly_return': 0.0
        }
        
        if not monte_carlo.get('success'):
            return metrics
        
        stats = monte_carlo.get('statistics', {})
        target_prob = monte_carlo.get('target_probability', {})
        
        # From simulation statistics
        metrics['probability_5x'] = stats.get('prob_5.0x', 0)
        metrics['probability_2x'] = stats.get('prob_2.0x', 0)
        metrics['probability_3x'] = stats.get('prob_3.0x', 0)
        metrics['probability_10x'] = stats.get('prob_10.0x', 0)
        metrics['probability_positive'] = stats.get('prob_positive_return', 0)
        metrics['probability_loss_20pct'] = stats.get('prob_loss_20pct', 0)
        
        metrics['expected_price'] = stats.get('mean_price', current_price)
        metrics['median_price'] = stats.get('median_price', current_price)
        metrics['best_case_price'] = stats.get('percentile_95', current_price)
        metrics['worst_case_price'] = stats.get('percentile_5', current_price)
        metrics['expected_return_pct'] = stats.get('mean_return_pct', 0)
        
        # From target probability
        metrics['required_monthly_return'] = target_prob.get('required_monthly_return', 
            (CONFIG.target_multiplier ** (1/12) - 1) * 100)
        
        return metrics
    
    def _calculate_score_components(self, results: Dict) -> Dict:
        """Calculate individual score components for the composite score"""
        
        components = {
            'probability_score': 0.0,
            'growth_score': 0.0,
            'volatility_score': 0.0,
            'momentum_score': 0.0,
            'risk_score': 0.0,
            'liquidity_score': 0.0,
            'technical_score': 0.0,
            'data_quality_bonus': 0.0
        }
        
        # === PROBABILITY SCORE (0-100) ===
        # Based on Monte Carlo probability of reaching 5x
        prob_5x = results.get('target_analysis', {}).get('probability_5x', 0)
        
        # Scale: 10% probability = 100 points (very aggressive for penny stocks)
        # More realistic: 5% = 50 points, 10% = 100 points
        components['probability_score'] = min(prob_5x * 10, 100)
        
        # === GROWTH SCORE (0-100) ===
        growth = results.get('growth_analysis', {})
        components['growth_score'] = growth.get('growth_score', 0)
        
        # === VOLATILITY SCORE (0-100) ===
        # Need some volatility for 5x, but not too extreme
        vol = results.get('volatility_analysis', {})
        annual_vol = vol.get('annual_volatility', 0)
        
        if 50 <= annual_vol <= 100:
            # Sweet spot for 5x potential
            components['volatility_score'] = 100
        elif 30 <= annual_vol < 50:
            components['volatility_score'] = 70
        elif 100 < annual_vol <= 150:
            components['volatility_score'] = 70
        elif 150 < annual_vol <= 200:
            components['volatility_score'] = 40
        elif annual_vol > 200:
            components['volatility_score'] = 20  # Too volatile
        else:
            components['volatility_score'] = 30  # Too stable for 5x
        
        # === MOMENTUM SCORE (0-100) ===
        tech = results.get('technical_indicators', {}).get('indicators', {})
        
        momentum_points = 0
        momentum_count = 0
        
        # RSI
        rsi = tech.get('rsi_current')
        if rsi is not None:
            if 40 <= rsi <= 70:
                momentum_points += 100  # Healthy range
            elif 30 <= rsi < 40 or 70 < rsi <= 80:
                momentum_points += 60
            elif rsi < 30:
                momentum_points += 80  # Oversold could be opportunity
            else:
                momentum_points += 30  # Overbought
            momentum_count += 1
        
        # MACD
        macd_signal = tech.get('macd_trading_signal')
        if macd_signal is not None:
            signal_scores = {
                SignalStrength.STRONG_BULLISH: 100,
                SignalStrength.BULLISH: 80,
                SignalStrength.NEUTRAL: 50,
                SignalStrength.BEARISH: 30,
                SignalStrength.STRONG_BEARISH: 10
            }
            momentum_points += signal_scores.get(macd_signal, 50)
            momentum_count += 1
        
        # Trend
        trend = tech.get('trend')
        if trend is not None:
            trend_scores = {
                Trend.STRONG_UP: 100,
                Trend.UP: 80,
                Trend.NEUTRAL: 50,
                Trend.DOWN: 30,
                Trend.STRONG_DOWN: 10
            }
            momentum_points += trend_scores.get(trend, 50)
            momentum_count += 1
        
        # Stochastic
        stoch_signal = tech.get('stoch_signal')
        if stoch_signal is not None:
            signal_scores = {
                SignalStrength.STRONG_BULLISH: 100,
                SignalStrength.BULLISH: 80,
                SignalStrength.NEUTRAL: 50,
                SignalStrength.BEARISH: 30,
                SignalStrength.STRONG_BEARISH: 10
            }
            momentum_points += signal_scores.get(stoch_signal, 50)
            momentum_count += 1
        
        if momentum_count > 0:
            components['momentum_score'] = momentum_points / momentum_count
        else:
            components['momentum_score'] = 50  # Neutral default
        
        # === RISK SCORE (0-100) ===
        # Lower risk = higher score, but for 5x we accept some risk
        risk = results.get('risk_analysis', {})
        
        risk_points = 0
        risk_count = 0
        
        # Sharpe Ratio
        sharpe = risk.get('sharpe_ratio', 0)
        if sharpe > 1.5:
            risk_points += 100
        elif sharpe > 1.0:
            risk_points += 80
        elif sharpe > 0.5:
            risk_points += 60
        elif sharpe > 0:
            risk_points += 40
        else:
            risk_points += 20
        risk_count += 1
        
        # Max Drawdown
        max_dd = abs(risk.get('max_drawdown', {}).get('max_drawdown_pct', 50))
        if max_dd < 20:
            risk_points += 100
        elif max_dd < 30:
            risk_points += 80
        elif max_dd < 40:
            risk_points += 60
        elif max_dd < 50:
            risk_points += 40
        else:
            risk_points += 20
        risk_count += 1
        
        # VaR
        var_pct = abs(risk.get('var', {}).get('var_1d_pct', 3))
        if var_pct < 2:
            risk_points += 100
        elif var_pct < 3:
            risk_points += 80
        elif var_pct < 5:
            risk_points += 60
        elif var_pct < 7:
            risk_points += 40
        else:
            risk_points += 20
        risk_count += 1
        
        if risk_count > 0:
            components['risk_score'] = risk_points / risk_count
        else:
            components['risk_score'] = 50
        
        # === LIQUIDITY SCORE (0-100) ===
        liq = results.get('liquidity_analysis', {})
        components['liquidity_score'] = liq.get('liquidity_score', 0)
        
        # === TECHNICAL SCORE (0-100) ===
        # Based on overall technical signal alignment
        tech_indicators = results.get('technical_indicators', {})
        calculated = tech_indicators.get('calculated', [])
        
        tech_points = 0
        tech_count = 0
        
        indicators_to_check = [
            ('rsi_signal', SignalStrength),
            ('macd_trading_signal', SignalStrength),
            ('bb_signal', SignalStrength),
            ('stoch_signal', SignalStrength),
            ('williams_r_signal', SignalStrength),
            ('adx_signal', SignalStrength)
        ]
        
        indicators = tech_indicators.get('indicators', {})
        
        for ind_name, _ in indicators_to_check:
            signal = indicators.get(ind_name)
            if signal is not None:
                signal_scores = {
                    SignalStrength.STRONG_BULLISH: 100,
                    SignalStrength.BULLISH: 75,
                    SignalStrength.NEUTRAL: 50,
                    SignalStrength.BEARISH: 25,
                    SignalStrength.STRONG_BEARISH: 0
                }
                tech_points += signal_scores.get(signal, 50)
                tech_count += 1
        
        if tech_count > 0:
            components['technical_score'] = tech_points / tech_count
        else:
            components['technical_score'] = 50
        
        # === DATA QUALITY BONUS (0-20) ===
        quality_level = results.get('quality_level', '')
        
        quality_bonuses = {
            'EXCELLENT': 20,
            'GOOD': 15,
            'FAIR': 10,
            'LIMITED': 5,
            'MINIMAL': 0
        }
        components['data_quality_bonus'] = quality_bonuses.get(quality_level, 0)
        
        return components
    
    def _calculate_composite_score(self, components: Dict) -> float:
        """
        Calculate the weighted composite score.
        
        Weights are configured in CONFIG:
        - Probability: 30%
        - Growth: 25%
        - Volatility: 20%
        - Momentum: 15%
        - Risk: 10%
        """
        
        # Primary components with configured weights
        weighted_score = (
            components.get('probability_score', 0) * CONFIG.weight_probability +
            components.get('growth_score', 0) * CONFIG.weight_growth +
            components.get('volatility_score', 0) * CONFIG.weight_volatility +
            components.get('momentum_score', 0) * CONFIG.weight_momentum +
            components.get('risk_score', 0) * CONFIG.weight_risk
        )
        
        # Secondary components as modifiers
        liquidity_modifier = (components.get('liquidity_score', 50) - 50) / 100 * 5
        technical_modifier = (components.get('technical_score', 50) - 50) / 100 * 5
        quality_bonus = components.get('data_quality_bonus', 0) / 5  # Up to 4 points
        
        # Calculate final score
        final_score = weighted_score + liquidity_modifier + technical_modifier + quality_bonus
        
        # Ensure score is between 0 and 100
        return max(0, min(100, final_score))
    
    def _determine_rating(self, score: float, results: Dict) -> Rating:
        """Determine the rating based on composite score and other factors"""
        
        # Base rating from score
        if score >= 70:
            rating = Rating.STRONG_BUY
        elif score >= 55:
            rating = Rating.BUY
        elif score >= 40:
            rating = Rating.HOLD
        elif score >= 25:
            rating = Rating.SELL
        else:
            rating = Rating.STRONG_SELL
        
        # Get analysis data
        target_analysis = results.get('target_analysis', {})
        risk_analysis = results.get('risk_analysis', {})
        liquidity = results.get('liquidity_analysis', {})
        
        # === UPGRADES ===
        # Boost if high 5x probability
        prob_5x = target_analysis.get('probability_5x', 0)
        if prob_5x > 15 and rating == Rating.BUY:
            rating = Rating.STRONG_BUY
        
        # === DOWNGRADES ===
        # Downgrade if extreme risk
        risk_rating = risk_analysis.get('risk_rating', '')
        if risk_rating == 'VERY HIGH':
            if rating == Rating.STRONG_BUY:
                rating = Rating.BUY
            elif rating == Rating.BUY:
                rating = Rating.HOLD
        
        # Downgrade if very low liquidity
        liq_rating = liquidity.get('liquidity_rating', '')
        if liq_rating == 'VERY LOW':
            if rating == Rating.STRONG_BUY:
                rating = Rating.BUY
        
        # Downgrade if minimal data quality (less confidence)
        quality_level = results.get('quality_level', '')
        if quality_level == 'MINIMAL':
            if rating == Rating.STRONG_BUY:
                rating = Rating.BUY
        
        # === SPECIAL CASE: High score should maintain good rating ===
        # If score is very high (75+), don't downgrade below BUY
        if score >= 75 and rating in [Rating.HOLD, Rating.SELL, Rating.STRONG_SELL]:
            rating = Rating.BUY
        
        # If score is excellent (80+), ensure at least STRONG BUY
        if score >= 80:
            rating = Rating.STRONG_BUY
        
        return rating
    
    def _generate_recommendation(self, results: Dict) -> str:
        """Generate detailed investment recommendation"""
        
        lines = []
        
        stock = results['stock']
        rating = results['rating']
        score = results['composite_score']
        current_price = results['current_price']
        target_price = results['target_price']
        
        # Header
        lines.append("=" * 60)
        lines.append(f"INVESTMENT RECOMMENDATION: {stock}")
        lines.append("=" * 60)
        lines.append("")
        
        # Rating and Score
        lines.append(f"RATING: {rating}")
        lines.append(f"COMPOSITE SCORE: {score:.1f} / 100")
        lines.append("")
        
        # Price Information
        lines.append("PRICE ANALYSIS:")
        lines.append(f"  Current Price: {format_currency(current_price)}")
        lines.append(f"  5x Target: {format_currency(target_price)}")
        
        target_analysis = results.get('target_analysis', {})
        lines.append(f"  5x Probability: {format_percentage(target_analysis.get('probability_5x', 0))}")
        lines.append(f"  Expected Return: {format_percentage(target_analysis.get('expected_return_pct', 0), include_sign=True)}")
        lines.append("")
        
        # Monthly growth required
        monthly_growth = target_analysis.get('required_monthly_return', 0)
        lines.append(f"  Monthly Growth Needed for 5x: {format_percentage(monthly_growth)}")
        lines.append("")
        
        # Key Strengths
        lines.append("KEY STRENGTHS:")
        strengths = self._identify_strengths(results)
        for strength in strengths[:5]:
            lines.append(f"  + {strength}")
        lines.append("")
        
        # Key Risks
        lines.append("KEY RISKS:")
        risks = self._identify_risks(results)
        for risk in risks[:5]:
            lines.append(f"  - {risk}")
        lines.append("")
        
        # Trading Levels
        trading = results.get('trading_levels', {})
        if trading:
            lines.append("SUGGESTED TRADING LEVELS:")
            lines.append(f"  Entry Zone: {format_currency(trading.get('entry_low', 0))} - {format_currency(trading.get('entry_high', 0))}")
            lines.append(f"  Stop Loss: {format_currency(trading.get('stop_loss', 0))} ({format_percentage(trading.get('stop_loss_pct', 0))})")
            lines.append(f"  Target 1 (2x): {format_currency(trading.get('target_2x', 0))}")
            lines.append(f"  Target 2 (5x): {format_currency(trading.get('target_5x', 0))}")
            lines.append("")
        
        # Action Items
        lines.append("RECOMMENDED ACTIONS:")
        actions = self._get_action_items(results)
        for i, action in enumerate(actions, 1):
            lines.append(f"  {i}. {action}")
        lines.append("")
        
        # Risk Warning
        if rating in [Rating.STRONG_BUY, Rating.BUY]:
            lines.append("POSITION SIZING:")
            lines.append("  - Maximum position: 5-10% of portfolio")
            lines.append("  - Consider scaling in over multiple buys")
            lines.append("  - Always use stop-loss orders")
            lines.append("")
        
        # Disclaimer
        lines.append("-" * 60)
        lines.append("DISCLAIMER: This is not financial advice. Always do your")
        lines.append("own research. Past performance does not guarantee future")
        lines.append("results. Only invest money you can afford to lose.")
        lines.append("-" * 60)
        
        return "\n".join(lines)
    
    def _identify_strengths(self, results: Dict) -> List[str]:
        """Identify key strengths of the stock"""
        
        strengths = []
        
        # Probability
        prob_5x = results.get('target_analysis', {}).get('probability_5x', 0)
        if prob_5x > 10:
            strengths.append(f"High 5x probability ({format_percentage(prob_5x)})")
        elif prob_5x > 5:
            strengths.append(f"Decent 5x probability ({format_percentage(prob_5x)})")
        
        # Growth
        growth = results.get('growth_analysis', {})
        if growth.get('growth_rating') in ['EXCELLENT', 'GOOD']:
            strengths.append(f"Strong growth characteristics ({growth.get('growth_rating')})")
        
        # Up/Down ratio
        big_moves = growth.get('big_move_analysis', {})
        up_down = big_moves.get('up_down_ratio', 1)
        if up_down > 1.5:
            strengths.append(f"More big up days than down days (ratio: {up_down:.1f})")
        
        # Momentum
        momentum = growth.get('momentum_analysis', {})
        if momentum.get('avg_momentum', 0) > 20:
            strengths.append("Strong positive momentum")
        
        # Technical signals
        tech = results.get('technical_indicators', {}).get('indicators', {})
        trend = tech.get('trend')
        if trend in [Trend.STRONG_UP, Trend.UP]:
            strengths.append(f"Positive trend ({trend})")
        
        # Volatility (opportunity)
        vol = results.get('volatility_analysis', {})
        if 50 <= vol.get('annual_volatility', 0) <= 100:
            strengths.append("Volatility in optimal range for growth")
        
        # Liquidity
        liq = results.get('liquidity_analysis', {})
        if liq.get('liquidity_rating') in ['EXCELLENT', 'GOOD']:
            strengths.append(f"Good liquidity ({liq.get('liquidity_rating')})")
        
        # Low from 52-week high
        price = results.get('price_analysis', {})
        pct_from_high = price.get('pct_from_52w_high', 0)
        if pct_from_high < -30:
            strengths.append(f"Trading {abs(pct_from_high):.0f}% below 52-week high (potential value)")
        
        # Sharpe ratio
        risk = results.get('risk_analysis', {})
        sharpe = risk.get('sharpe_ratio', 0)
        if sharpe > 1:
            strengths.append(f"Good risk-adjusted returns (Sharpe: {sharpe:.2f})")
        
        return strengths if strengths else ["Analysis in progress"]
    
    def _identify_risks(self, results: Dict) -> List[str]:
        """Identify key risks of the stock"""
        
        risks = []
        
        # Data quality
        if results.get('quality_level') in ['MINIMAL', 'LIMITED']:
            risks.append(f"Limited historical data ({results.get('data_days', 0)} days)")
        
        # Volatility (risk)
        vol = results.get('volatility_analysis', {})
        annual_vol = vol.get('annual_volatility', 0)
        if annual_vol > 100:
            risks.append(f"High volatility ({format_percentage(annual_vol)} annual)")
        
        # Drawdown
        risk = results.get('risk_analysis', {})
        max_dd = abs(risk.get('max_drawdown', {}).get('max_drawdown_pct', 0))
        if max_dd > 40:
            risks.append(f"Significant historical drawdowns ({format_percentage(max_dd)})")
        
        # VaR
        var_pct = abs(risk.get('var', {}).get('var_1d_pct', 0))
        if var_pct > 5:
            risks.append(f"High daily value at risk ({format_percentage(var_pct)})")
        
        # Negative momentum
        growth = results.get('growth_analysis', {})
        momentum = growth.get('momentum_analysis', {})
        if momentum.get('avg_momentum', 0) < -10:
            risks.append("Negative price momentum")
        
        # Liquidity
        liq = results.get('liquidity_analysis', {})
        if liq.get('liquidity_rating') in ['VERY LOW', 'LOW']:
            risks.append(f"Low trading liquidity ({liq.get('liquidity_rating')})")
        
        # Zero volume days
        zero_vol = liq.get('zero_volume_pct', 0)
        if zero_vol > 20:
            risks.append(f"Many zero-volume days ({format_percentage(zero_vol)})")
        
        # Technical signals
        tech = results.get('technical_indicators', {}).get('indicators', {})
        trend = tech.get('trend')
        if trend in [Trend.STRONG_DOWN, Trend.DOWN]:
            risks.append(f"Negative trend ({trend})")
        
        # Low probability
        prob_5x = results.get('target_analysis', {}).get('probability_5x', 0)
        if prob_5x < 3:
            risks.append(f"Low probability of reaching 5x target ({format_percentage(prob_5x)})")
        
        # Monthly growth challenge
        monthly_growth = results.get('target_analysis', {}).get('required_monthly_return', 0)
        if monthly_growth > 15:
            risks.append(f"Requires {format_percentage(monthly_growth)} monthly growth for 5x")
        
        return risks if risks else ["Standard penny stock risks apply"]
    
    def _get_action_items(self, results: Dict) -> List[str]:
        """Get recommended action items based on rating"""
        
        rating = results['rating']
        actions = []
        
        if rating == Rating.STRONG_BUY:
            actions = [
                "Consider building position within the entry zone",
                "Set stop-loss at suggested level immediately after purchase",
                "Plan to take partial profits at 2x target",
                "Monitor weekly and re-analyze monthly",
                "Scale in over 2-3 purchases to average entry price"
            ]
        elif rating == Rating.BUY:
            actions = [
                "Add to watchlist for potential entry",
                "Wait for price to enter the suggested entry zone",
                "Set alerts for the entry zone prices",
                "Use strict stop-loss discipline",
                "Consider smaller position size due to moderate conviction"
            ]
        elif rating == Rating.HOLD:
            actions = [
                "Monitor but do not initiate new position",
                "Wait for improved momentum or lower entry price",
                "If already holding, maintain with stop-loss",
                "Re-evaluate in 2-4 weeks",
                "Look for better opportunities elsewhere"
            ]
        elif rating == Rating.SELL:
            actions = [
                "Avoid initiating new positions",
                "If holding, consider reducing exposure",
                "Set tight stop-loss if maintaining position",
                "Look for exit opportunities on bounces",
                "Focus on higher-rated opportunities"
            ]
        else:  # STRONG_SELL
            actions = [
                "Do not purchase this stock",
                "If holding, consider exiting position",
                "Protect capital by avoiding this stock",
                "Re-evaluate only after significant changes",
                "Focus on better opportunities"
            ]
        
        return actions
    
    def _calculate_trading_levels(self, results: Dict) -> Dict:
        """Calculate suggested trading levels"""
        
        current_price = results['current_price']
        target_price = results['target_price']
        
        # Use ATR if available, otherwise use volatility
        tech = results.get('technical_indicators', {}).get('indicators', {})
        atr_pct = tech.get('atr_percent_current', 0)
        
        if atr_pct == 0:
            # Estimate from volatility
            vol = results.get('volatility_analysis', {})
            daily_vol = vol.get('daily_volatility', 2)
            atr_pct = daily_vol * 2
        
        # Entry zone: Current price down to 10-15% below
        entry_high = current_price
        entry_low = current_price * 0.85
        
        # Stop loss: 25-30% below entry
        stop_loss = current_price * 0.70
        stop_loss_pct = -30
        
        # Targets
        target_2x = current_price * 2
        target_3x = current_price * 3
        target_5x = target_price
        
        # Support/Resistance based
        support = tech.get('support_levels', [])
        resistance = tech.get('resistance_levels', [])
        
        # Adjust entry zone based on support
        if support:
            nearest_support = support[0] if support else current_price * 0.9
            entry_low = max(entry_low, nearest_support * 0.98)
        
        # Adjust stop based on support
        if support and len(support) > 1:
            second_support = support[1]
            stop_loss = max(stop_loss, second_support * 0.95)
        
        return {
            'entry_high': entry_high,
            'entry_low': entry_low,
            'stop_loss': stop_loss,
            'stop_loss_pct': stop_loss_pct,
            'target_2x': target_2x,
            'target_3x': target_3x,
            'target_5x': target_5x,
            'nearest_support': support[0] if support else None,
            'nearest_resistance': resistance[0] if resistance else None,
            'risk_reward_ratio': safe_divide(target_5x - current_price, current_price - stop_loss)
        }
    
    def get_score_breakdown(self, stock_name: str) -> Optional[Dict]:
        """Get detailed score breakdown for a stock"""
        
        if stock_name not in self.results_cache:
            return None
        
        results = self.results_cache[stock_name]
        components = results.get('score_components', {})
        
        breakdown = {
            'stock': stock_name,
            'composite_score': results.get('composite_score', 0),
            'rating': str(results.get('rating', Rating.INSUFFICIENT_DATA)),
            'components': {
                'Probability (30%)': {
                    'score': components.get('probability_score', 0),
                    'weighted': components.get('probability_score', 0) * CONFIG.weight_probability,
                    'description': f"5x probability: {results.get('target_analysis', {}).get('probability_5x', 0):.1f}%"
                },
                'Growth (25%)': {
                    'score': components.get('growth_score', 0),
                    'weighted': components.get('growth_score', 0) * CONFIG.weight_growth,
                    'description': f"Rating: {results.get('growth_analysis', {}).get('growth_rating', 'N/A')}"
                },
                'Volatility (20%)': {
                    'score': components.get('volatility_score', 0),
                    'weighted': components.get('volatility_score', 0) * CONFIG.weight_volatility,
                    'description': f"Annual: {results.get('volatility_analysis', {}).get('annual_volatility', 0):.1f}%"
                },
                'Momentum (15%)': {
                    'score': components.get('momentum_score', 0),
                    'weighted': components.get('momentum_score', 0) * CONFIG.weight_momentum,
                    'description': f"Trend: {results.get('technical_indicators', {}).get('indicators', {}).get('trend', 'N/A')}"
                },
                'Risk (10%)': {
                    'score': components.get('risk_score', 0),
                    'weighted': components.get('risk_score', 0) * CONFIG.weight_risk,
                    'description': f"Sharpe: {results.get('risk_analysis', {}).get('sharpe_ratio', 0):.2f}"
                }
            },
            'modifiers': {
                'Liquidity': components.get('liquidity_score', 0),
                'Technical': components.get('technical_score', 0),
                'Data Quality Bonus': components.get('data_quality_bonus', 0)
            }
        }
        
        return breakdown
    
    def compare_stocks(self, stock_names: List[str]) -> pd.DataFrame:
        """
        Create comparison table for multiple stocks.
        
        Args:
            stock_names: List of stock names to compare
            
        Returns:
            DataFrame with comparison data
        """
        
        comparison_data = []
        
        for stock in stock_names:
            if stock not in self.results_cache:
                continue
            
            results = self.results_cache[stock]
            
            row = {
                'Stock': stock,
                'Price': results.get('current_price', 0),
                'Score': results.get('composite_score', 0),
                'Rating': str(results.get('rating', '')),
                '5x Prob': results.get('target_analysis', {}).get('probability_5x', 0),
                'Volatility': results.get('volatility_analysis', {}).get('annual_volatility', 0),
                'Trend': str(results.get('technical_indicators', {}).get('indicators', {}).get('trend', '')),
                'Sharpe': results.get('risk_analysis', {}).get('sharpe_ratio', 0),
                'Max DD': abs(results.get('risk_analysis', {}).get('max_drawdown', {}).get('max_drawdown_pct', 0)),
                'Liquidity': results.get('liquidity_analysis', {}).get('liquidity_rating', ''),
                'Data Days': results.get('data_days', 0)
            }
            
            comparison_data.append(row)
        
        df = pd.DataFrame(comparison_data)
        
        if len(df) > 0:
            df = df.sort_values('Score', ascending=False).reset_index(drop=True)
        
        return df


# =============================================================================
# CREATE GLOBAL SCORER INSTANCE
# =============================================================================

scorer = FiveXScorer()

# =============================================================================
# TEXT REPORT GENERATOR
# =============================================================================

class ReportGenerator:
    """
    Generates comprehensive text reports for stocks and portfolios.
    All reports are Windows-compatible with UTF-8 encoding.
    """
    
    def __init__(self):
        self.reports_generated = []
    
    def generate_stock_report(self, results: Dict) -> Optional[str]:
        """
        Generate comprehensive text report for a single stock.
        
        Args:
            results: Analysis results dictionary
            
        Returns:
            Path to saved report file or None
        """
        
        if not results:
            return None
        
        stock = results.get('stock', 'Unknown')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        report_file = os.path.join(
            CONFIG.analysis_folder, 
            f"{stock}_analysis_{timestamp}.txt"
        )
        
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                self._write_header(f, results)
                self._write_executive_summary(f, results)
                self._write_price_analysis(f, results)
                self._write_technical_analysis(f, results)
                self._write_volatility_analysis(f, results)
                self._write_risk_analysis(f, results)
                self._write_growth_analysis(f, results)
                self._write_liquidity_analysis(f, results)
                self._write_monte_carlo_analysis(f, results)
                self._write_score_breakdown(f, results)
                self._write_recommendation(f, results)
                self._write_disclaimer(f)
            
            self.reports_generated.append(report_file)
            logger.info(f"{stock}: Report saved to {report_file}")
            
            return report_file
            
        except Exception as e:
            logger.error(f"{stock}: Failed to generate report - {e}")
            return None
    
    def _write_header(self, f, results: Dict):
        """Write report header"""
        
        f.write("=" * 80 + "\n")
        f.write("5X PENNY STOCK ANALYSIS REPORT\n")
        f.write("=" * 80 + "\n\n")
        
        f.write(f"Stock: {results.get('stock', 'Unknown')}\n")
        f.write(f"Analysis Date: {results.get('analysis_date', 'Unknown')}\n")
        f.write(f"Analysis Time: {results.get('analysis_timestamp', 'Unknown')}\n")
        f.write(f"Data Period: {results.get('start_date', 'Unknown')} to {results.get('end_date', 'Unknown')}\n")
        f.write(f"Trading Days: {results.get('data_days', 0)}\n")
        f.write(f"Data Quality: {results.get('quality_level', 'Unknown')} (Score: {results.get('quality_score', 0):.0f}/100)\n")
        f.write(f"Analysis Mode: {results.get('analysis_mode', 'Unknown')}\n")
        f.write("\n")
    
    def _write_executive_summary(self, f, results: Dict):
        """Write executive summary section"""
        
        f.write("=" * 80 + "\n")
        f.write("EXECUTIVE SUMMARY\n")
        f.write("=" * 80 + "\n\n")
        
        current_price = results.get('current_price', 0)
        target_price = results.get('target_price', 0)
        rating = results.get('rating', Rating.INSUFFICIENT_DATA)
        score = results.get('composite_score', 0)
        
        f.write(f"RATING: {rating}\n")
        f.write(f"COMPOSITE SCORE: {score:.1f} / 100\n")
        f.write("\n")
        
        f.write(f"Current Price: {format_currency(current_price)}\n")
        f.write(f"5X Target Price: {format_currency(target_price)}\n")
        
        target = results.get('target_analysis', {})
        f.write(f"5X Probability: {format_percentage(target.get('probability_5x', 0))}\n")
        f.write(f"2X Probability: {format_percentage(target.get('probability_2x', 0))}\n")
        f.write(f"Expected Return: {format_percentage(target.get('expected_return_pct', 0), include_sign=True)}\n")
        f.write(f"Required Monthly Return for 5X: {format_percentage(target.get('required_monthly_return', 0))}\n")
        f.write("\n")
        
        # Score breakdown summary
        components = results.get('score_components', {})
        f.write("Score Components:\n")
        f.write(f"  - Probability Score: {components.get('probability_score', 0):.1f}/100\n")
        f.write(f"  - Growth Score: {components.get('growth_score', 0):.1f}/100\n")
        f.write(f"  - Volatility Score: {components.get('volatility_score', 0):.1f}/100\n")
        f.write(f"  - Momentum Score: {components.get('momentum_score', 0):.1f}/100\n")
        f.write(f"  - Risk Score: {components.get('risk_score', 0):.1f}/100\n")
        f.write("\n")
    
    def _write_price_analysis(self, f, results: Dict):
        """Write price analysis section"""
        
        f.write("=" * 80 + "\n")
        f.write("PRICE ANALYSIS\n")
        f.write("=" * 80 + "\n\n")
        
        price = results.get('price_analysis', {})
        
        f.write(f"Current Price: {format_currency(price.get('current_price', 0))}\n")
        f.write(f"52-Week High: {format_currency(price.get('price_52w_high', 0))}\n")
        f.write(f"52-Week Low: {format_currency(price.get('price_52w_low', 0))}\n")
        f.write(f"All-Time High: {format_currency(price.get('price_all_time_high', 0))}\n")
        f.write(f"All-Time Low: {format_currency(price.get('price_all_time_low', 0))}\n")
        f.write("\n")
        
        f.write(f"From 52-Week High: {format_percentage(price.get('pct_from_52w_high', 0), include_sign=True)}\n")
        f.write(f"From 52-Week Low: {format_percentage(price.get('pct_from_52w_low', 0), include_sign=True)}\n")
        f.write(f"Position in Range: {format_percentage(price.get('position_in_range', 0))} (0=Low, 100=High)\n")
        f.write("\n")
        
        f.write(f"Average Price: {format_currency(price.get('avg_price', 0))}\n")
        f.write(f"Median Price: {format_currency(price.get('median_price', 0))}\n")
        f.write(f"Price Std Dev: {format_currency(price.get('price_std', 0))}\n")
        f.write(f"Price Range: {format_percentage(price.get('price_range_pct', 0))}\n")
        f.write("\n")
    
    def _write_technical_analysis(self, f, results: Dict):
        """Write technical analysis section"""
        
        f.write("=" * 80 + "\n")
        f.write("TECHNICAL ANALYSIS\n")
        f.write("=" * 80 + "\n\n")
        
        tech = results.get('technical_indicators', {})
        indicators = tech.get('indicators', {})
        calculated = tech.get('calculated', [])
        skipped = tech.get('skipped', [])
        
        f.write(f"Indicators Calculated: {len(calculated)}\n")
        f.write(f"Indicators Skipped: {len(skipped)}\n")
        f.write("\n")
        
        # Trend
        trend = indicators.get('trend')
        if trend:
            f.write(f"TREND: {trend}\n\n")
        
        # RSI
        rsi = indicators.get('rsi_current')
        if rsi is not None:
            rsi_signal = indicators.get('rsi_signal', SignalStrength.NEUTRAL)
            f.write(f"RSI (14): {rsi:.1f}\n")
            f.write(f"  Signal: {rsi_signal}\n")
            if rsi > CONFIG.rsi_overbought:
                f.write(f"  Status: OVERBOUGHT (>{CONFIG.rsi_overbought})\n")
            elif rsi < CONFIG.rsi_oversold:
                f.write(f"  Status: OVERSOLD (<{CONFIG.rsi_oversold})\n")
            else:
                f.write("  Status: NEUTRAL\n")
            f.write("\n")
        
        # MACD
        macd = indicators.get('macd_current')
        if macd is not None:
            macd_sig = indicators.get('macd_signal_current')
            histogram = indicators.get('macd_histogram')
            hist_val = histogram.iloc[-1] if histogram is not None and len(histogram) > 0 else 0
            
            f.write(f"MACD:\n")
            f.write(f"  MACD Line: {macd:.4f}\n")
            f.write(f"  Signal Line: {macd_sig:.4f}\n")
            f.write(f"  Histogram: {hist_val:.4f}\n")
            f.write(f"  Signal: {indicators.get('macd_trading_signal', SignalStrength.NEUTRAL)}\n")
            f.write("\n")
        
        # Bollinger Bands
        bb_upper = indicators.get('bb_upper')
        if bb_upper is not None and len(bb_upper) > 0:
            f.write(f"Bollinger Bands (20, 2):\n")
            f.write(f"  Upper: {format_currency(bb_upper.iloc[-1])}\n")
            f.write(f"  Middle: {format_currency(indicators.get('bb_middle').iloc[-1])}\n")
            f.write(f"  Lower: {format_currency(indicators.get('bb_lower').iloc[-1])}\n")
            percent_b = indicators.get('bb_percent_b')
            if percent_b is not None and len(percent_b) > 0:
                f.write(f"  %B: {percent_b.iloc[-1]:.2f}\n")
            f.write(f"  Signal: {indicators.get('bb_signal', SignalStrength.NEUTRAL)}\n")
            f.write("\n")
        
        # Stochastic
        stoch_k = indicators.get('stoch_k_current')
        if stoch_k is not None:
            stoch_d = indicators.get('stoch_d_current')
            f.write(f"Stochastic (14, 3):\n")
            f.write(f"  %K: {stoch_k:.1f}\n")
            f.write(f"  %D: {stoch_d:.1f}\n")
            f.write(f"  Signal: {indicators.get('stoch_signal', SignalStrength.NEUTRAL)}\n")
            f.write("\n")
        
        # Williams %R
        williams = indicators.get('williams_r_current')
        if williams is not None:
            f.write(f"Williams %R (14): {williams:.1f}\n")
            f.write(f"  Signal: {indicators.get('williams_r_signal', SignalStrength.NEUTRAL)}\n")
            f.write("\n")
        
        # ADX
        adx = indicators.get('adx_current')
        if adx is not None:
            f.write(f"ADX (14):\n")
            f.write(f"  ADX: {adx:.1f}\n")
            f.write(f"  +DI: {indicators.get('plus_di_current', 0):.1f}\n")
            f.write(f"  -DI: {indicators.get('minus_di_current', 0):.1f}\n")
            f.write(f"  Description: {indicators.get('adx_description', 'N/A')}\n")
            f.write("\n")
        
        # ATR
        atr = indicators.get('atr_current')
        if atr is not None:
            atr_pct = indicators.get('atr_percent_current', 0)
            f.write(f"ATR (14): {format_currency(atr)} ({format_percentage(atr_pct)})\n")
            f.write("\n")
        
        # Support/Resistance
        support = indicators.get('support_levels', [])
        resistance = indicators.get('resistance_levels', [])
        
        if support or resistance:
            f.write("Support/Resistance Levels:\n")
            if support:
                f.write("  Support: " + ", ".join([format_currency(s) for s in support]) + "\n")
            if resistance:
                f.write("  Resistance: " + ", ".join([format_currency(r) for r in resistance]) + "\n")
            f.write("\n")
        
        # Market Regime
        regime = indicators.get('market_regime')
        if regime:
            f.write(f"Market Regime: {regime}\n\n")
        
        # Skipped indicators
        if skipped:
            f.write("Indicators Not Calculated (insufficient data or missing columns):\n")
            for skip in skipped[:5]:
                f.write(f"  - {skip}\n")
            f.write("\n")
    
    def _write_volatility_analysis(self, f, results: Dict):
        """Write volatility analysis section"""
        
        f.write("=" * 80 + "\n")
        f.write("VOLATILITY ANALYSIS\n")
        f.write("=" * 80 + "\n\n")
        
        vol = results.get('volatility_analysis', {})
        
        f.write(f"Daily Volatility: {format_percentage(vol.get('daily_volatility', 0))}\n")
        f.write(f"Weekly Volatility: {format_percentage(vol.get('weekly_volatility', 0))}\n")
        f.write(f"Monthly Volatility: {format_percentage(vol.get('monthly_volatility', 0))}\n")
        f.write(f"Annual Volatility: {format_percentage(vol.get('annual_volatility', 0))}\n")
        f.write("\n")
        
        f.write(f"Upside Volatility: {format_percentage(vol.get('upside_volatility', 0))}\n")
        f.write(f"Downside Volatility: {format_percentage(vol.get('downside_volatility', 0))}\n")
        f.write(f"Volatility Skew: {vol.get('volatility_skew', 0):.2f}\n")
        f.write("\n")
        
        f.write(f"Current vs Historical: {format_percentage(vol.get('current_vs_historical', 0), include_sign=True)}\n")
        f.write(f"Volatility Regime: {vol.get('volatility_regime', 'Unknown')}\n")
        f.write("\n")
    
    def _write_risk_analysis(self, f, results: Dict):
        """Write risk analysis section"""
        
        f.write("=" * 80 + "\n")
        f.write("RISK ANALYSIS\n")
        f.write("=" * 80 + "\n\n")
        
        risk = results.get('risk_analysis', {})
        
        # VaR
        var_data = risk.get('var', {})
        f.write("Value at Risk (VaR) at 95% Confidence:\n")
        f.write(f"  1-Day VaR: {format_percentage(var_data.get('var_1d_pct', 0))}\n")
        f.write(f"  5-Day VaR: {format_percentage(var_data.get('var_5d', 0))}\n")
        f.write(f"  10-Day VaR: {format_percentage(var_data.get('var_10d', 0))}\n")
        f.write("\n")
        
        # CVaR
        cvar_data = risk.get('cvar', {})
        f.write("Conditional VaR (Expected Shortfall) at 95%:\n")
        f.write(f"  1-Day CVaR: {format_percentage(cvar_data.get('cvar_1d_pct', 0))}\n")
        f.write(f"  5-Day CVaR: {format_percentage(cvar_data.get('cvar_5d', 0))}\n")
        f.write("\n")
        
        # Ratios
        f.write(f"Sharpe Ratio: {risk.get('sharpe_ratio', 0):.2f}\n")
        f.write(f"Sortino Ratio: {risk.get('sortino_ratio', 0):.2f}\n")
        f.write(f"Calmar Ratio: {risk.get('calmar_ratio', 0):.2f}\n")
        f.write("\n")
        
        # Drawdown
        dd = risk.get('max_drawdown', {})
        f.write("Maximum Drawdown:\n")
        f.write(f"  Max Drawdown: {format_percentage(dd.get('max_drawdown_pct', 0))}\n")
        f.write(f"  Duration: {dd.get('max_drawdown_duration', 0)} days\n")
        f.write(f"  Current Drawdown: {format_percentage(dd.get('current_drawdown_pct', 0))}\n")
        f.write(f"  Avg Recovery Time: {dd.get('avg_recovery_time', 0):.1f} days\n")
        f.write("\n")
        
        f.write(f"Overall Risk Rating: {risk.get('risk_rating', 'Unknown')}\n")
        f.write("\n")
    
    def _write_growth_analysis(self, f, results: Dict):
        """Write growth analysis section"""
        
        f.write("=" * 80 + "\n")
        f.write("GROWTH POTENTIAL ANALYSIS\n")
        f.write("=" * 80 + "\n\n")
        
        growth = results.get('growth_analysis', {})
        
        f.write(f"Growth Score: {growth.get('growth_score', 0):.1f}/100\n")
        f.write(f"Growth Rating: {growth.get('growth_rating', 'Unknown')}\n")
        f.write("\n")
        
        # Big moves
        big_moves = growth.get('big_move_analysis', {})
        f.write("Big Move Analysis:\n")
        f.write(f"  Big Up Days (>5%): {big_moves.get('big_up_days', 0)}\n")
        f.write(f"  Big Down Days (>5%): {big_moves.get('big_down_days', 0)}\n")
        f.write(f"  Very Big Up Days (>10%): {big_moves.get('very_big_up_days', 0)}\n")
        f.write(f"  Very Big Down Days (>10%): {big_moves.get('very_big_down_days', 0)}\n")
        f.write(f"  Up/Down Ratio: {big_moves.get('up_down_ratio', 0):.2f}\n")
        f.write(f"  Max Single Day Gain: {format_percentage(big_moves.get('max_single_day_gain', 0))}\n")
        f.write(f"  Max Single Day Loss: {format_percentage(big_moves.get('max_single_day_loss', 0))}\n")
        f.write("\n")
        
        # Momentum
        momentum = growth.get('momentum_analysis', {})
        f.write("Momentum Analysis:\n")
        f.write(f"  1-Week: {format_percentage(momentum.get('momentum_1w', 0), include_sign=True)}\n")
        f.write(f"  1-Month: {format_percentage(momentum.get('momentum_1m', 0), include_sign=True)}\n")
        f.write(f"  3-Month: {format_percentage(momentum.get('momentum_3m', 0), include_sign=True)}\n")
        f.write(f"  6-Month: {format_percentage(momentum.get('momentum_6m', 0), include_sign=True)}\n")
        f.write(f"  1-Year: {format_percentage(momentum.get('momentum_1y', 0), include_sign=True)}\n")
        f.write(f"  Average Momentum: {format_percentage(momentum.get('avg_momentum', 0), include_sign=True)}\n")
        f.write(f"  Momentum Consistency: {format_percentage(momentum.get('momentum_consistency', 0))}\n")
        f.write("\n")
        
        # Recovery
        recovery = growth.get('recovery_analysis', {})
        f.write("Recovery Analysis:\n")
        f.write(f"  Currently in Drawdown: {'Yes' if recovery.get('current_in_drawdown', False) else 'No'}\n")
        f.write(f"  Current Drawdown: {format_percentage(recovery.get('current_drawdown_pct', 0))}\n")
        f.write(f"  Recovery Success Rate: {format_percentage(recovery.get('recovery_success_rate', 0))}\n")
        f.write(f"  Avg Recovery Time: {recovery.get('avg_recovery_time', 0):.1f} days\n")
        f.write("\n")
    
    def _write_liquidity_analysis(self, f, results: Dict):
        """Write liquidity analysis section"""
        
        f.write("=" * 80 + "\n")
        f.write("LIQUIDITY ANALYSIS\n")
        f.write("=" * 80 + "\n\n")
        
        liq = results.get('liquidity_analysis', {})
        
        if not liq.get('has_volume_data', False):
            f.write("Volume data not available for liquidity analysis.\n\n")
            return
        
        f.write(f"Liquidity Score: {liq.get('liquidity_score', 0):.1f}/100\n")
        f.write(f"Liquidity Rating: {liq.get('liquidity_rating', 'Unknown')}\n")
        f.write("\n")
        
        f.write(f"Average Daily Volume: {format_number(liq.get('avg_daily_volume', 0))}\n")
        f.write(f"Average Daily Value: {format_currency(liq.get('avg_daily_value', 0))}\n")
        f.write(f"Volume Trend: {liq.get('volume_trend', 'Unknown')}\n")
        f.write(f"Recent Volume Change: {format_percentage(liq.get('recent_volume_change', 0), include_sign=True)}\n")
        f.write("\n")
        
        f.write(f"Zero Volume Days: {format_percentage(liq.get('zero_volume_pct', 0))}\n")
        f.write(f"Volume Volatility: {liq.get('volume_volatility', 0):.2f}\n")
        f.write(f"Volume Spike Days: {liq.get('volume_spike_days', 0)}\n")
        f.write("\n")
    
    def _write_monte_carlo_analysis(self, f, results: Dict):
        """Write Monte Carlo simulation section"""
        
        f.write("=" * 80 + "\n")
        f.write("MONTE CARLO SIMULATION\n")
        f.write("=" * 80 + "\n\n")
        
        mc = results.get('monte_carlo', {})
        
        if not mc.get('success', False):
            f.write(f"Monte Carlo simulation not completed.\n")
            if 'error' in mc:
                f.write(f"Reason: {mc['error']}\n")
            f.write("\n")
            return
        
        f.write(f"Method: {mc.get('method', 'Unknown')}\n")
        f.write(f"Simulations: {mc.get('num_simulations', 0):,}\n")
        f.write(f"Time Horizon: {mc.get('num_days', 0)} days\n")
        f.write("\n")
        
        stats = mc.get('statistics', {})
        current = results.get('current_price', 0)
        
        f.write("Projected Price Statistics:\n")
        f.write(f"  Current Price: {format_currency(current)}\n")
        f.write(f"  Mean Projected: {format_currency(stats.get('mean_price', 0))}\n")
        f.write(f"  Median Projected: {format_currency(stats.get('median_price', 0))}\n")
        f.write(f"  5th Percentile: {format_currency(stats.get('percentile_5', 0))}\n")
        f.write(f"  25th Percentile: {format_currency(stats.get('percentile_25', 0))}\n")
        f.write(f"  75th Percentile: {format_currency(stats.get('percentile_75', 0))}\n")
        f.write(f"  95th Percentile: {format_currency(stats.get('percentile_95', 0))}\n")
        f.write("\n")
        
        f.write("Return Probabilities:\n")
        f.write(f"  Positive Return: {format_percentage(stats.get('prob_positive_return', 0))}\n")
        f.write(f"  50%+ Gain: {format_percentage(stats.get('prob_gain_50pct', 0))}\n")
        f.write(f"  2X Return: {format_percentage(stats.get('prob_2.0x', 0))}\n")
        f.write(f"  3X Return: {format_percentage(stats.get('prob_3.0x', 0))}\n")
        f.write(f"  5X Return: {format_percentage(stats.get('prob_5.0x', 0))}\n")
        f.write(f"  10X Return: {format_percentage(stats.get('prob_10.0x', 0))}\n")
        f.write("\n")
        
        f.write("Loss Probabilities:\n")
        f.write(f"  Any Loss: {format_percentage(stats.get('prob_loss', 0))}\n")
        f.write(f"  20%+ Loss: {format_percentage(stats.get('prob_loss_20pct', 0))}\n")
        f.write("\n")
        
        # Confidence intervals
        ci_95 = mc.get('confidence_interval_95', {})
        ci_90 = mc.get('confidence_interval_90', {})
        
        if ci_95:
            f.write("Confidence Intervals:\n")
            f.write(f"  95% CI: {format_currency(ci_95.get('lower', 0))} - {format_currency(ci_95.get('upper', 0))}\n")
        if ci_90:
            f.write(f"  90% CI: {format_currency(ci_90.get('lower', 0))} - {format_currency(ci_90.get('upper', 0))}\n")
        f.write("\n")
    
    def _write_score_breakdown(self, f, results: Dict):
        """Write score breakdown section"""
        
        f.write("=" * 80 + "\n")
        f.write("SCORE BREAKDOWN\n")
        f.write("=" * 80 + "\n\n")
        
        components = results.get('score_components', {})
        score = results.get('composite_score', 0)
        
        f.write(f"COMPOSITE SCORE: {score:.1f} / 100\n\n")
        
        f.write("Component Scores (weighted):\n")
        f.write("-" * 50 + "\n")
        
        # Probability
        prob_score = components.get('probability_score', 0)
        prob_weighted = prob_score * CONFIG.weight_probability
        f.write(f"Probability Score:  {prob_score:6.1f} x {CONFIG.weight_probability:.0%} = {prob_weighted:6.1f}\n")
        
        # Growth
        growth_score = components.get('growth_score', 0)
        growth_weighted = growth_score * CONFIG.weight_growth
        f.write(f"Growth Score:       {growth_score:6.1f} x {CONFIG.weight_growth:.0%} = {growth_weighted:6.1f}\n")
        
        # Volatility
        vol_score = components.get('volatility_score', 0)
        vol_weighted = vol_score * CONFIG.weight_volatility
        f.write(f"Volatility Score:   {vol_score:6.1f} x {CONFIG.weight_volatility:.0%} = {vol_weighted:6.1f}\n")
        
        # Momentum
        mom_score = components.get('momentum_score', 0)
        mom_weighted = mom_score * CONFIG.weight_momentum
        f.write(f"Momentum Score:     {mom_score:6.1f} x {CONFIG.weight_momentum:.0%} = {mom_weighted:6.1f}\n")
        
        # Risk
        risk_score = components.get('risk_score', 0)
        risk_weighted = risk_score * CONFIG.weight_risk
        f.write(f"Risk Score:         {risk_score:6.1f} x {CONFIG.weight_risk:.0%} = {risk_weighted:6.1f}\n")
        
        f.write("-" * 50 + "\n")
        
        subtotal = prob_weighted + growth_weighted + vol_weighted + mom_weighted + risk_weighted
        f.write(f"Subtotal:                                    {subtotal:6.1f}\n")
        
        f.write("\nModifiers:\n")
        f.write(f"  Liquidity Modifier: {(components.get('liquidity_score', 50) - 50) / 100 * 5:+.1f}\n")
        f.write(f"  Technical Modifier: {(components.get('technical_score', 50) - 50) / 100 * 5:+.1f}\n")
        f.write(f"  Data Quality Bonus: {components.get('data_quality_bonus', 0) / 5:+.1f}\n")
        f.write("\n")
        
        f.write(f"FINAL SCORE: {score:.1f}\n")
        f.write("\n")
        
        # Rating scale
        f.write("Rating Scale:\n")
        f.write("  70+ : STRONG BUY\n")
        f.write("  55-69: BUY\n")
        f.write("  40-54: HOLD\n")
        f.write("  25-39: SELL\n")
        f.write("  <25 : STRONG SELL\n")
        f.write("\n")
    
    def _write_recommendation(self, f, results: Dict):
        """Write recommendation section"""
        
        f.write("=" * 80 + "\n")
        f.write("INVESTMENT RECOMMENDATION\n")
        f.write("=" * 80 + "\n\n")
        
        recommendation = results.get('recommendation', 'No recommendation available.')
        f.write(recommendation)
        f.write("\n\n")
        
        # Trading levels
        trading = results.get('trading_levels', {})
        if trading:
            f.write("TRADING LEVELS:\n")
            f.write("-" * 40 + "\n")
            f.write(f"Entry Zone: {format_currency(trading.get('entry_low', 0))} - {format_currency(trading.get('entry_high', 0))}\n")
            f.write(f"Stop Loss: {format_currency(trading.get('stop_loss', 0))} ({trading.get('stop_loss_pct', 0)}%)\n")
            f.write(f"Target 1 (2X): {format_currency(trading.get('target_2x', 0))}\n")
            f.write(f"Target 2 (3X): {format_currency(trading.get('target_3x', 0))}\n")
            f.write(f"Target 3 (5X): {format_currency(trading.get('target_5x', 0))}\n")
            f.write(f"Risk/Reward Ratio: {trading.get('risk_reward_ratio', 0):.1f}\n")
            
            if trading.get('nearest_support'):
                f.write(f"Nearest Support: {format_currency(trading.get('nearest_support'))}\n")
            if trading.get('nearest_resistance'):
                f.write(f"Nearest Resistance: {format_currency(trading.get('nearest_resistance'))}\n")
            f.write("\n")
    
    def _write_disclaimer(self, f):
        """Write disclaimer section"""
        
        f.write("=" * 80 + "\n")
        f.write("DISCLAIMER\n")
        f.write("=" * 80 + "\n\n")
        
        f.write("IMPORTANT - PLEASE READ CAREFULLY:\n\n")
        
        f.write("1. This analysis is for EDUCATIONAL and INFORMATIONAL purposes only.\n")
        f.write("2. This is NOT financial advice or a recommendation to buy or sell.\n")
        f.write("3. 5X targets are EXTREMELY AMBITIOUS and carry VERY HIGH RISK.\n")
        f.write("4. Penny stocks are inherently volatile and speculative.\n")
        f.write("5. You may lose ALL of your invested capital.\n")
        f.write("6. Past performance does NOT guarantee future results.\n")
        f.write("7. Monte Carlo simulations are probabilistic estimates only.\n")
        f.write("8. Always conduct your own research before investing.\n")
        f.write("9. Only invest money you can afford to lose COMPLETELY.\n")
        f.write("10. Consider consulting a qualified financial advisor.\n")
        f.write("\n")
        
        f.write("The authors and developers of this tool accept NO responsibility\n")
        f.write("for any trading losses or financial damages that may result from\n")
        f.write("using this analysis or following any recommendations herein.\n")
        f.write("\n")
        
        f.write("=" * 80 + "\n")
        f.write(f"Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 80 + "\n")
    
    def generate_summary_report(self, all_results: List[Dict]) -> Optional[str]:
        """
        Generate master summary report for all analyzed stocks.
        
        Args:
            all_results: List of analysis results dictionaries
            
        Returns:
            Path to saved report file or None
        """
        
        if not all_results:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = os.path.join(CONFIG.results_folder, f'master_summary_{timestamp}.txt')
        
        # Sort by score
        sorted_results = sorted(
            all_results, 
            key=lambda x: x.get('composite_score', 0), 
            reverse=True
        )
        
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                # Header
                f.write("=" * 100 + "\n")
                f.write("5X PENNY STOCK HUNTER - MASTER SUMMARY REPORT\n")
                f.write("=" * 100 + "\n\n")
                
                f.write(f"Report Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Total Stocks Analyzed: {len(all_results)}\n")
                f.write(f"Target: {CONFIG.target_multiplier}X in {CONFIG.target_months} months\n")
                f.write(f"Price Range: {format_currency(CONFIG.min_price)} - {format_currency(CONFIG.max_price)}\n")
                f.write(f"Minimum Data: {CONFIG.min_data_days} trading days\n")
                f.write("\n")
                
                # Ranking table
                f.write("=" * 100 + "\n")
                f.write("STOCK RANKINGS BY 5X POTENTIAL\n")
                f.write("=" * 100 + "\n\n")
                
                # Header row
                header = f"{'Rank':<5}{'Stock':<12}{'Price':>10}{'Score':>8}{'5X Prob':>10}{'Rating':<14}{'Vol%':>8}{'Sharpe':>8}{'Quality':<10}\n"
                f.write(header)
                f.write("-" * 100 + "\n")
                
                for i, result in enumerate(sorted_results, 1):
                    stock = result.get('stock', 'Unknown')[:11]
                    price = result.get('current_price', 0)
                    score = result.get('composite_score', 0)
                    prob = result.get('target_analysis', {}).get('probability_5x', 0)
                    rating = str(result.get('rating', ''))[:13]
                    vol = result.get('volatility_analysis', {}).get('annual_volatility', 0)
                    sharpe = result.get('risk_analysis', {}).get('sharpe_ratio', 0)
                    quality = result.get('quality_level', '')[:9]
                    
                    row = f"{i:<5}{stock:<12}{price:>10.2f}{score:>8.1f}{prob:>9.1f}%{rating:<14}{vol:>7.1f}%{sharpe:>8.2f}{quality:<10}\n"
                    f.write(row)
                
                f.write("\n")
                
                # Statistics
                f.write("=" * 100 + "\n")
                f.write("ANALYSIS STATISTICS\n")
                f.write("=" * 100 + "\n\n")
                
                scores = [r.get('composite_score', 0) for r in all_results]
                probs = [r.get('target_analysis', {}).get('probability_5x', 0) for r in all_results]
                
                f.write(f"Score Statistics:\n")
                f.write(f"  Average: {np.mean(scores):.1f}\n")
                f.write(f"  Median: {np.median(scores):.1f}\n")
                f.write(f"  Highest: {np.max(scores):.1f}\n")
                f.write(f"  Lowest: {np.min(scores):.1f}\n")
                f.write("\n")
                
                f.write(f"5X Probability Statistics:\n")
                f.write(f"  Average: {np.mean(probs):.1f}%\n")
                f.write(f"  Stocks with >10% probability: {sum(1 for p in probs if p > 10)}\n")
                f.write(f"  Stocks with >5% probability: {sum(1 for p in probs if p > 5)}\n")
                f.write("\n")
                
                # Rating distribution
                ratings = [str(r.get('rating', '')) for r in all_results]
                f.write("Rating Distribution:\n")
                for rating in ['STRONG BUY', 'BUY', 'HOLD', 'SELL', 'STRONG SELL']:
                    count = ratings.count(rating)
                    pct = count / len(ratings) * 100 if ratings else 0
                    f.write(f"  {rating:<12}: {count:3} ({pct:5.1f}%)\n")
                f.write("\n")
                
                # Top picks
                f.write("=" * 100 + "\n")
                f.write("TOP 5 PICKS\n")
                f.write("=" * 100 + "\n\n")
                
                for i, result in enumerate(sorted_results[:5], 1):
                    f.write(f"{i}. {result.get('stock', 'Unknown')}\n")
                    f.write(f"   Price: {format_currency(result.get('current_price', 0))}\n")
                    f.write(f"   Score: {result.get('composite_score', 0):.1f}/100 ({result.get('rating', '')})\n")
                    f.write(f"   5X Probability: {result.get('target_analysis', {}).get('probability_5x', 0):.1f}%\n")
                    f.write(f"   5X Target: {format_currency(result.get('target_price', 0))}\n")
                    
                    trading = result.get('trading_levels', {})
                    if trading:
                        f.write(f"   Entry Zone: {format_currency(trading.get('entry_low', 0))} - {format_currency(trading.get('entry_high', 0))}\n")
                        f.write(f"   Stop Loss: {format_currency(trading.get('stop_loss', 0))}\n")
                    f.write("\n")
                
                # Disclaimer
                f.write("=" * 100 + "\n")
                f.write("DISCLAIMER\n")
                f.write("=" * 100 + "\n\n")
                f.write("This analysis is for educational purposes only. Not financial advice.\n")
                f.write("Penny stocks carry high risk. Only invest what you can afford to lose.\n")
                f.write("Always do your own research before making investment decisions.\n")
                f.write("\n")
                f.write("=" * 100 + "\n")
            
            logger.info(f"Master summary saved to {report_file}")
            return report_file
            
        except Exception as e:
            logger.error(f"Failed to generate master summary: {e}")
            return None


# =============================================================================
# CHART GENERATOR
# =============================================================================

class ChartGenerator:
    """
    Generates comprehensive charts for stocks.
    Creates both individual analysis charts and dashboard views.
    """
    
    def __init__(self):
        self.charts_generated = []
    
    def generate_stock_charts(self, stock_name: str, 
                               df: pd.DataFrame, 
                               results: Dict) -> Optional[str]:
        """
        Generate comprehensive charts for a stock.
        
        Args:
            stock_name: Name of the stock
            df: DataFrame with stock data
            results: Analysis results dictionary
            
        Returns:
            Path to saved chart file or None
        """
        
        if df is None or len(df) < 20:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        chart_file = os.path.join(CONFIG.charts_folder, f'{stock_name}_dashboard_{timestamp}.png')
        
        try:
            # Create figure with subplots
            fig = plt.figure(figsize=(16, 14))
            fig.patch.set_facecolor('white')
            
            # Define grid
            gs = fig.add_gridspec(4, 3, hspace=0.3, wspace=0.3)
            
            # 1. Price Chart (top, full width)
            ax1 = fig.add_subplot(gs[0, :])
            self._plot_price_chart(ax1, df, results)
            
            # 2. Returns Distribution
            ax2 = fig.add_subplot(gs[1, 0])
            self._plot_returns_distribution(ax2, df)
            
            # 3. Cumulative Returns
            ax3 = fig.add_subplot(gs[1, 1])
            self._plot_cumulative_returns(ax3, df)
            
            # 4. Volume Chart
            ax4 = fig.add_subplot(gs[1, 2])
            self._plot_volume(ax4, df)
            
            # 5. Drawdown Chart
            ax5 = fig.add_subplot(gs[2, 0])
            self._plot_drawdown(ax5, df)
            
            # 6. Technical Indicators
            ax6 = fig.add_subplot(gs[2, 1])
            self._plot_technical_summary(ax6, results)
            
            # 7. Monte Carlo Distribution
            ax7 = fig.add_subplot(gs[2, 2])
            self._plot_monte_carlo(ax7, results)
            
            # 8. Score Breakdown
            ax8 = fig.add_subplot(gs[3, 0])
            self._plot_score_breakdown(ax8, results)
            
            # 9. Target Probabilities
            ax9 = fig.add_subplot(gs[3, 1])
            self._plot_target_probabilities(ax9, results)
            
            # 10. Summary Info
            ax10 = fig.add_subplot(gs[3, 2])
            self._plot_summary_info(ax10, results)
            
            # Main title
            rating = results.get('rating', Rating.INSUFFICIENT_DATA)
            score = results.get('composite_score', 0)
            fig.suptitle(
                f"{stock_name} - 5X Analysis Dashboard | Score: {score:.1f}/100 | Rating: {rating}",
                fontsize=14, 
                fontweight='bold',
                y=0.98
            )
            
            # Save
            plt.savefig(chart_file, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close(fig)
            
            self.charts_generated.append(chart_file)
            logger.info(f"{stock_name}: Dashboard saved to {chart_file}")
            
            return chart_file
            
        except Exception as e:
            logger.error(f"{stock_name}: Failed to generate charts - {e}")
            plt.close('all')
            return None
    
    def _plot_price_chart(self, ax, df: pd.DataFrame, results: Dict):
        """Plot price chart with moving averages"""
        
        ax.plot(df['Date'], df['Close'], label='Price', linewidth=1.5, color='#2E86AB')
        
        # Moving averages
        if 'MA_20' in df.columns:
            ax.plot(df['Date'], df['MA_20'], label='MA(20)', 
                   linewidth=1, color='#F6AE2D', alpha=0.8)
        if 'MA_50' in df.columns:
            ax.plot(df['Date'], df['MA_50'], label='MA(50)', 
                   linewidth=1, color='#E94F37', alpha=0.8)
        
        # Trading levels
        trading = results.get('trading_levels', {})
        current_price = results.get('current_price', 0)
        
        if trading.get('stop_loss'):
            ax.axhline(trading['stop_loss'], color='red', linestyle='--', 
                      alpha=0.5, label=f"Stop: {format_currency(trading['stop_loss'])}")
        
        if trading.get('target_2x'):
            ax.axhline(trading['target_2x'], color='green', linestyle='--', 
                      alpha=0.5, label=f"2X: {format_currency(trading['target_2x'])}")
        
        ax.set_title(f"Price Chart - Current: {format_currency(current_price)}", fontweight='bold')
        ax.set_ylabel('Price')
        ax.legend(loc='upper left', fontsize=8)
        ax.grid(True, alpha=0.3)
        
        # Format x-axis
        ax.tick_params(axis='x', rotation=45)
    
    def _plot_returns_distribution(self, ax, df: pd.DataFrame):
        """Plot returns distribution histogram"""
        
        if 'Returns' not in df.columns:
            ax.text(0.5, 0.5, 'No returns data', ha='center', va='center')
            return
        
        returns = df['Returns'].dropna() * 100
        
        ax.hist(returns, bins=40, alpha=0.7, color='#28A745', edgecolor='black', linewidth=0.5)
        ax.axvline(returns.mean(), color='red', linestyle='--', linewidth=2, 
                  label=f'Mean: {returns.mean():.2f}%')
        ax.axvline(0, color='black', linestyle='-', alpha=0.5)
        
        ax.set_title('Daily Returns Distribution', fontweight='bold')
        ax.set_xlabel('Return (%)')
        ax.set_ylabel('Frequency')
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)
    
    def _plot_cumulative_returns(self, ax, df: pd.DataFrame):
        """Plot cumulative returns"""
        
        if 'Returns' not in df.columns:
            ax.text(0.5, 0.5, 'No returns data', ha='center', va='center')
            return
        
        returns = df['Returns'].dropna()
        cumulative = (1 + returns).cumprod() - 1
        
        # Color based on value
        ax.fill_between(
            df['Date'].iloc[1:len(cumulative)+1], 
            cumulative * 100, 0,
            where=(cumulative >= 0),
            color='#28A745', alpha=0.3
        )
        ax.fill_between(
            df['Date'].iloc[1:len(cumulative)+1], 
            cumulative * 100, 0,
            where=(cumulative < 0),
            color='#DC3545', alpha=0.3
        )
        ax.plot(df['Date'].iloc[1:len(cumulative)+1], cumulative * 100, 
               color='#2E86AB', linewidth=1.5)
        
        ax.axhline(0, color='black', linestyle='-', alpha=0.3)
        ax.set_title('Cumulative Returns', fontweight='bold')
        ax.set_ylabel('Return (%)')
        ax.grid(True, alpha=0.3)
        ax.tick_params(axis='x', rotation=45)
    
    def _plot_volume(self, ax, df: pd.DataFrame):
        """Plot volume chart"""
        
        if 'Volume' not in df.columns or df['Volume'].isna().all():
            ax.text(0.5, 0.5, 'No volume data', ha='center', va='center', transform=ax.transAxes)
            ax.set_title('Volume', fontweight='bold')
            return
        
        # Color bars based on price direction
        colors = []
        for i in range(len(df)):
            if i == 0:
                colors.append('#808080')
            elif df['Close'].iloc[i] >= df['Close'].iloc[i-1]:
                colors.append('#28A745')
            else:
                colors.append('#DC3545')
        
        ax.bar(df['Date'], df['Volume'], color=colors, alpha=0.7, width=1)
        
        if 'Volume_MA_20' in df.columns:
            ax.plot(df['Date'], df['Volume_MA_20'], color='#F6AE2D', 
                   linewidth=1.5, label='MA(20)')
            ax.legend(fontsize=8)
        
        ax.set_title('Trading Volume', fontweight='bold')
        ax.set_ylabel('Volume')
        ax.grid(True, alpha=0.3)
        ax.tick_params(axis='x', rotation=45)
        
        # Format y-axis for large numbers
        ax.ticklabel_format(style='scientific', axis='y', scilimits=(0,0))
    
    def _plot_drawdown(self, ax, df: pd.DataFrame):
        """Plot drawdown chart"""
        
        if 'Close' not in df.columns:
            ax.text(0.5, 0.5, 'No price data', ha='center', va='center')
            return
        
        prices = df['Close'].values
        running_max = np.maximum.accumulate(prices)
        drawdown = np.where(running_max > 0, (prices - running_max) / running_max * 100, 0)
        
        ax.fill_between(df['Date'], drawdown, 0, color='#DC3545', alpha=0.4)
        ax.plot(df['Date'], drawdown, color='#DC3545', linewidth=1)
        
        ax.set_title('Drawdown Analysis', fontweight='bold')
        ax.set_ylabel('Drawdown (%)')
        ax.grid(True, alpha=0.3)
        ax.tick_params(axis='x', rotation=45)
        
        # Add max drawdown annotation
        max_dd = drawdown.min()
        ax.axhline(max_dd, color='darkred', linestyle='--', alpha=0.5)
        ax.text(df['Date'].iloc[len(df)//2], max_dd, f'Max: {max_dd:.1f}%', 
               fontsize=8, color='darkred')
    
    def _plot_technical_summary(self, ax, results: Dict):
        """Plot technical indicators summary"""
        
        ax.axis('off')
        
        tech = results.get('technical_indicators', {}).get('indicators', {})
        
        # Build text summary
        lines = []
        lines.append("TECHNICAL INDICATORS")
        lines.append("-" * 30)
        
        # Trend
        trend = tech.get('trend')
        if trend:
            lines.append(f"Trend: {trend}")
        
        # RSI
        rsi = tech.get('rsi_current')
        if rsi is not None:
            signal = tech.get('rsi_signal', '')
            lines.append(f"RSI(14): {rsi:.1f} ({signal})")
        
        # MACD
        macd_signal = tech.get('macd_trading_signal')
        if macd_signal:
            lines.append(f"MACD Signal: {macd_signal}")
        
        # Stochastic
        stoch_k = tech.get('stoch_k_current')
        if stoch_k is not None:
            stoch_d = tech.get('stoch_d_current', 0)
            lines.append(f"Stochastic: {stoch_k:.0f}/{stoch_d:.0f}")
        
        # ADX
        adx = tech.get('adx_current')
        if adx is not None:
            lines.append(f"ADX: {adx:.1f}")
            lines.append(f"  {tech.get('adx_description', '')}")
        
        # ATR
        atr_pct = tech.get('atr_percent_current')
        if atr_pct is not None:
            lines.append(f"ATR%: {atr_pct:.2f}%")
        
        # Display
        text = '\n'.join(lines)
        ax.text(0.05, 0.95, text, transform=ax.transAxes, fontsize=9,
               verticalalignment='top', fontfamily='monospace',
               bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
        ax.set_title('Technical Summary', fontweight='bold')
    
    def _plot_monte_carlo(self, ax, results: Dict):
        """Plot Monte Carlo simulation results"""
        
        mc = results.get('monte_carlo', {})
        
        if not mc.get('success'):
            ax.text(0.5, 0.5, 'Simulation not available', 
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title('Monte Carlo Simulation', fontweight='bold')
            return
        
        final_prices = mc.get('final_prices')
        
        if final_prices is None or len(final_prices) == 0:
            ax.text(0.5, 0.5, 'No simulation data', 
                   ha='center', va='center', transform=ax.transAxes)
            ax.set_title('Monte Carlo Simulation', fontweight='bold')
            return
        
        # Plot distribution of final prices
        ax.hist(final_prices, bins=50, alpha=0.7, color='#6C757D', edgecolor='black', linewidth=0.5)
        
        current = results.get('current_price', 0)
        target = results.get('target_price', 0)
        
        ax.axvline(current, color='blue', linestyle='-', linewidth=2, label=f'Current: {format_currency(current)}')
        ax.axvline(target, color='green', linestyle='--', linewidth=2, label=f'5X Target: {format_currency(target)}')
        
        ax.set_title('Projected Price Distribution (1 Year)', fontweight='bold')
        ax.set_xlabel('Price')
        ax.set_ylabel('Frequency')
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)
    
    def _plot_score_breakdown(self, ax, results: Dict):
        """Plot score breakdown as horizontal bar chart"""
        
        components = results.get('score_components', {})
        
        categories = ['Probability', 'Growth', 'Volatility', 'Momentum', 'Risk']
        scores = [
            components.get('probability_score', 0),
            components.get('growth_score', 0),
            components.get('volatility_score', 0),
            components.get('momentum_score', 0),
            components.get('risk_score', 0)
        ]
        
        colors = ['#2E86AB', '#28A745', '#F6AE2D', '#E94F37', '#6C757D']
        
        y_pos = np.arange(len(categories))
        
        bars = ax.barh(y_pos, scores, color=colors, alpha=0.8, edgecolor='black', linewidth=0.5)
        
        ax.set_yticks(y_pos)
        ax.set_yticklabels(categories)
        ax.set_xlim(0, 100)
        ax.set_xlabel('Score')
        ax.set_title('Score Breakdown', fontweight='bold')
        ax.grid(True, alpha=0.3, axis='x')
        
        # Add value labels
        for bar, score in zip(bars, scores):
            width = bar.get_width()
            ax.text(width + 2, bar.get_y() + bar.get_height()/2,
                   f'{score:.0f}', va='center', fontsize=8)
    
    def _plot_target_probabilities(self, ax, results: Dict):
        """Plot target probability bars"""
        
        target = results.get('target_analysis', {})
        mc = results.get('monte_carlo', {}).get('statistics', {})
        
        targets = ['Positive', '2X', '3X', '5X', '10X']
        probs = [
            mc.get('prob_positive_return', 0),
            mc.get('prob_2.0x', 0),
            mc.get('prob_3.0x', 0),
            mc.get('prob_5.0x', 0),
            mc.get('prob_10.0x', 0)
        ]
        
        colors = ['#28A745' if p > 20 else '#F6AE2D' if p > 5 else '#DC3545' for p in probs]
        
        bars = ax.bar(targets, probs, color=colors, alpha=0.8, edgecolor='black', linewidth=0.5)
        
        ax.set_ylabel('Probability (%)')
        ax.set_title('Return Probabilities', fontweight='bold')
        ax.grid(True, alpha=0.3, axis='y')
        
        # Add value labels
        for bar, prob in zip(bars, probs):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2, height + 1,
                   f'{prob:.1f}%', ha='center', fontsize=8)
    
    def _plot_summary_info(self, ax, results: Dict):
        """Plot summary information box"""
        
        ax.axis('off')
        
        rating = results.get('rating', Rating.INSUFFICIENT_DATA)
        score = results.get('composite_score', 0)
        current = results.get('current_price', 0)
        target = results.get('target_price', 0)
        prob_5x = results.get('target_analysis', {}).get('probability_5x', 0)
        
        trading = results.get('trading_levels', {})
        
        lines = []
        lines.append("ANALYSIS SUMMARY")
        lines.append("=" * 35)
        lines.append(f"Rating: {rating}")
        lines.append(f"Score: {score:.1f}/100")
        lines.append("")
        lines.append(f"Current Price: {format_currency(current)}")
        lines.append(f"5X Target: {format_currency(target)}")
        lines.append(f"5X Probability: {prob_5x:.1f}%")
        lines.append("")
        
        if trading:
            lines.append("TRADING LEVELS:")
            lines.append(f"Entry: {format_currency(trading.get('entry_low', 0))} - {format_currency(trading.get('entry_high', 0))}")
            lines.append(f"Stop Loss: {format_currency(trading.get('stop_loss', 0))}")
            lines.append(f"Target 2X: {format_currency(trading.get('target_2x', 0))}")
            lines.append(f"R/R Ratio: {trading.get('risk_reward_ratio', 0):.1f}")
        
        text = '\n'.join(lines)
        
        # Color based on rating
        rating_colors = {
            Rating.STRONG_BUY: '#28A745',
            Rating.BUY: '#90EE90',
            Rating.HOLD: '#FFD700',
            Rating.SELL: '#FFB6C1',
            Rating.STRONG_SELL: '#DC3545'
        }
        box_color = rating_colors.get(rating, '#F5F5F5')
        
        ax.text(0.05, 0.95, text, transform=ax.transAxes, fontsize=9,
               verticalalignment='top', fontfamily='monospace',
               bbox=dict(boxstyle='round', facecolor=box_color, alpha=0.6))
        
        ax.set_title('Summary', fontweight='bold')
    
    def generate_comparison_chart(self, all_results: List[Dict]) -> Optional[str]:
        """Generate comparison chart for multiple stocks"""
        
        if not all_results or len(all_results) < 2:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        chart_file = os.path.join(CONFIG.charts_folder, f'comparison_{timestamp}.png')
        
        try:
            # Sort by score
            sorted_results = sorted(
                all_results, 
                key=lambda x: x.get('composite_score', 0), 
                reverse=True
            )[:15]  # Top 15
            
            fig, axes = plt.subplots(2, 2, figsize=(14, 10))
            fig.patch.set_facecolor('white')
            
            # 1. Score comparison
            ax1 = axes[0, 0]
            stocks = [r.get('stock', '')[:10] for r in sorted_results]
            scores = [r.get('composite_score', 0) for r in sorted_results]
            colors = [get_rating_color(r.get('rating', Rating.HOLD)) for r in sorted_results]
            
            bars = ax1.barh(stocks[::-1], scores[::-1], color=colors[::-1], alpha=0.8)
            ax1.set_xlabel('Composite Score')
            ax1.set_title('Stocks Ranked by Score', fontweight='bold')
            ax1.grid(True, alpha=0.3, axis='x')
            ax1.set_xlim(0, 100)
            
            # 2. 5X Probability comparison
            ax2 = axes[0, 1]
            probs = [r.get('target_analysis', {}).get('probability_5x', 0) for r in sorted_results]
            
            ax2.barh(stocks[::-1], probs[::-1], color='#2E86AB', alpha=0.8)
            ax2.set_xlabel('5X Probability (%)')
            ax2.set_title('5X Probability Ranking', fontweight='bold')
            ax2.grid(True, alpha=0.3, axis='x')
            
            # 3. Score vs Probability scatter
            ax3 = axes[1, 0]
            all_scores = [r.get('composite_score', 0) for r in all_results]
            all_probs = [r.get('target_analysis', {}).get('probability_5x', 0) for r in all_results]
            all_names = [r.get('stock', '') for r in all_results]
            
            scatter = ax3.scatter(all_scores, all_probs, c=all_scores, 
                                  cmap='RdYlGn', s=100, alpha=0.7, edgecolor='black')
            
            # Label top performers
            for i, name in enumerate(all_names):
                if all_scores[i] >= 60 or all_probs[i] >= 10:
                    ax3.annotate(name[:8], (all_scores[i], all_probs[i]), 
                               fontsize=7, alpha=0.8)
            
            ax3.set_xlabel('Composite Score')
            ax3.set_ylabel('5X Probability (%)')
            ax3.set_title('Score vs Probability', fontweight='bold')
            ax3.grid(True, alpha=0.3)
            plt.colorbar(scatter, ax=ax3, label='Score')
            
            # 4. Rating distribution
            ax4 = axes[1, 1]
            ratings = [str(r.get('rating', '')) for r in all_results]
            rating_counts = {}
            for r in ratings:
                rating_counts[r] = rating_counts.get(r, 0) + 1
            
            rating_order = ['STRONG BUY', 'BUY', 'HOLD', 'SELL', 'STRONG SELL']
            ordered_counts = [rating_counts.get(r, 0) for r in rating_order]
            rating_colors = ['#28A745', '#90EE90', '#FFD700', '#FFB6C1', '#DC3545']
            
            ax4.pie(ordered_counts, labels=rating_order, colors=rating_colors,
                   autopct='%1.1f%%', startangle=90)
            ax4.set_title('Rating Distribution', fontweight='bold')
            
            plt.suptitle('Stock Comparison Dashboard', fontsize=14, fontweight='bold', y=0.98)
            plt.tight_layout(rect=[0, 0, 1, 0.96])
            
            plt.savefig(chart_file, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close(fig)
            
            logger.info(f"Comparison chart saved to {chart_file}")
            return chart_file
            
        except Exception as e:
            logger.error(f"Failed to generate comparison chart: {e}")
            plt.close('all')
            return None


# =============================================================================
# CREATE GLOBAL INSTANCES
# =============================================================================

report_generator = ReportGenerator()
chart_generator = ChartGenerator()

# =============================================================================
# CSV AND EXCEL EXPORT
# =============================================================================

class DataExporter:
    """
    Export analysis results to various formats:
    - CSV files
    - Excel workbooks with formatting
    - JSON files
    """
    
    def __init__(self):
        self.exports_generated = []
    
    def export_to_csv(self, all_results: List[Dict], 
                      filename: str = None) -> Optional[str]:
        """
        Export all results to CSV file.
        
        Args:
            all_results: List of analysis results
            filename: Output filename (optional)
            
        Returns:
            Path to saved file or None
        """
        
        if not all_results:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        if filename is None:
            filename = f'analysis_results_{timestamp}.csv'
        
        filepath = os.path.join(CONFIG.export_folder, filename)
        
        try:
            # Flatten results for CSV
            rows = []
            
            for result in all_results:
                row = self._flatten_result(result)
                rows.append(row)
            
            df = pd.DataFrame(rows)
            
            # Sort by score
            if 'composite_score' in df.columns:
                df = df.sort_values('composite_score', ascending=False)
            
            df.to_csv(filepath, index=False, encoding='utf-8')
            
            self.exports_generated.append(filepath)
            logger.info(f"CSV exported to {filepath}")
            
            return filepath
            
        except Exception as e:
            logger.error(f"CSV export failed: {e}")
            return None
    
    def _flatten_result(self, result: Dict) -> Dict:
        """Flatten nested result dictionary for CSV export"""
        
        flat = {}
        
        # Basic info
        flat['stock'] = result.get('stock', '')
        flat['current_price'] = result.get('current_price', 0)
        flat['target_price'] = result.get('target_price', 0)
        flat['composite_score'] = result.get('composite_score', 0)
        flat['rating'] = str(result.get('rating', ''))
        flat['data_days'] = result.get('data_days', 0)
        flat['quality_level'] = result.get('quality_level', '')
        flat['analysis_date'] = result.get('analysis_date', '')
        
        # Target analysis
        target = result.get('target_analysis', {})
        flat['prob_5x'] = target.get('probability_5x', 0)
        flat['prob_2x'] = target.get('probability_2x', 0)
        flat['prob_positive'] = target.get('probability_positive', 0)
        flat['expected_return_pct'] = target.get('expected_return_pct', 0)
        flat['required_monthly_return'] = target.get('required_monthly_return', 0)
        
        # Price analysis
        price = result.get('price_analysis', {})
        flat['price_52w_high'] = price.get('price_52w_high', 0)
        flat['price_52w_low'] = price.get('price_52w_low', 0)
        flat['pct_from_52w_high'] = price.get('pct_from_52w_high', 0)
        flat['pct_from_52w_low'] = price.get('pct_from_52w_low', 0)
        
        # Volatility
        vol = result.get('volatility_analysis', {})
        flat['daily_volatility'] = vol.get('daily_volatility', 0)
        flat['annual_volatility'] = vol.get('annual_volatility', 0)
        flat['volatility_regime'] = vol.get('volatility_regime', '')
        
        # Risk
        risk = result.get('risk_analysis', {})
        flat['sharpe_ratio'] = risk.get('sharpe_ratio', 0)
        flat['sortino_ratio'] = risk.get('sortino_ratio', 0)
        flat['max_drawdown_pct'] = risk.get('max_drawdown', {}).get('max_drawdown_pct', 0)
        flat['var_1d_pct'] = risk.get('var', {}).get('var_1d_pct', 0)
        flat['risk_rating'] = risk.get('risk_rating', '')
        
        # Growth
        growth = result.get('growth_analysis', {})
        flat['growth_score'] = growth.get('growth_score', 0)
        flat['growth_rating'] = growth.get('growth_rating', '')
        
        big_moves = growth.get('big_move_analysis', {})
        flat['big_up_days'] = big_moves.get('big_up_days', 0)
        flat['big_down_days'] = big_moves.get('big_down_days', 0)
        flat['up_down_ratio'] = big_moves.get('up_down_ratio', 0)
        
        momentum = growth.get('momentum_analysis', {})
        flat['momentum_1m'] = momentum.get('momentum_1m', 0)
        flat['momentum_3m'] = momentum.get('momentum_3m', 0)
        
        # Technical
        tech = result.get('technical_indicators', {}).get('indicators', {})
        flat['trend'] = str(tech.get('trend', ''))
        flat['rsi'] = tech.get('rsi_current', 0)
        flat['adx'] = tech.get('adx_current', 0)
        
        # Liquidity
        liq = result.get('liquidity_analysis', {})
        flat['avg_daily_volume'] = liq.get('avg_daily_volume', 0)
        flat['liquidity_score'] = liq.get('liquidity_score', 0)
        flat['liquidity_rating'] = liq.get('liquidity_rating', '')
        
        # Trading levels
        trading = result.get('trading_levels', {})
        flat['entry_low'] = trading.get('entry_low', 0)
        flat['entry_high'] = trading.get('entry_high', 0)
        flat['stop_loss'] = trading.get('stop_loss', 0)
        flat['target_2x'] = trading.get('target_2x', 0)
        flat['risk_reward_ratio'] = trading.get('risk_reward_ratio', 0)
        
        # Score components
        components = result.get('score_components', {})
        flat['probability_score'] = components.get('probability_score', 0)
        flat['growth_component_score'] = components.get('growth_score', 0)
        flat['volatility_score'] = components.get('volatility_score', 0)
        flat['momentum_score'] = components.get('momentum_score', 0)
        flat['risk_score'] = components.get('risk_score', 0)
        
        return flat
    
    def export_to_excel(self, all_results: List[Dict],
                        filename: str = None) -> Optional[str]:
        """
        Export results to formatted Excel workbook.
        
        Args:
            all_results: List of analysis results
            filename: Output filename (optional)
            
        Returns:
            Path to saved file or None
        """
        
        if not EXCEL_AVAILABLE:
            logger.warning("Excel export not available (openpyxl not installed)")
            return None
        
        if not all_results:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        if filename is None:
            filename = f'analysis_results_{timestamp}.xlsx'
        
        filepath = os.path.join(CONFIG.export_folder, filename)
        
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
            from openpyxl.utils.dataframe import dataframe_to_rows
            from openpyxl.formatting.rule import ColorScaleRule, FormulaRule
            
            wb = Workbook()
            
            # === SUMMARY SHEET ===
            ws_summary = wb.active
            ws_summary.title = "Summary"
            self._create_summary_sheet(ws_summary, all_results)
            
            # === DETAILED DATA SHEET ===
            ws_data = wb.create_sheet("Detailed Data")
            self._create_data_sheet(ws_data, all_results)
            
            # === TOP PICKS SHEET ===
            ws_top = wb.create_sheet("Top Picks")
            self._create_top_picks_sheet(ws_top, all_results)
            
            # === STATISTICS SHEET ===
            ws_stats = wb.create_sheet("Statistics")
            self._create_statistics_sheet(ws_stats, all_results)
            
            # Save workbook
            wb.save(filepath)
            
            self.exports_generated.append(filepath)
            logger.info(f"Excel exported to {filepath}")
            
            return filepath
            
        except Exception as e:
            logger.error(f"Excel export failed: {e}")
            return None
    
    def _create_summary_sheet(self, ws, all_results: List[Dict]):
        """Create summary sheet in Excel"""
        
        # Title
        ws['A1'] = "5X PENNY STOCK HUNTER - ANALYSIS SUMMARY"
        ws['A1'].font = Font(size=16, bold=True)
        ws.merge_cells('A1:H1')
        
        # Report info
        ws['A3'] = f"Report Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        ws['A4'] = f"Total Stocks Analyzed: {len(all_results)}"
        ws['A5'] = f"Target: {CONFIG.target_multiplier}X in {CONFIG.target_months} months"
        
        # Headers for ranking table
        headers = ['Rank', 'Stock', 'Price', 'Score', '5X Prob', 'Rating', 
                   'Volatility', 'Sharpe', 'Quality']
        
        start_row = 7
        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=start_row, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.font = Font(bold=True, color="FFFFFF")
            cell.alignment = Alignment(horizontal='center')
        
        # Sort results
        sorted_results = sorted(
            all_results,
            key=lambda x: x.get('composite_score', 0),
            reverse=True
        )
        
        # Data rows
        for i, result in enumerate(sorted_results, 1):
            row = start_row + i
            
            ws.cell(row=row, column=1, value=i)
            ws.cell(row=row, column=2, value=result.get('stock', ''))
            ws.cell(row=row, column=3, value=result.get('current_price', 0))
            ws.cell(row=row, column=4, value=round(result.get('composite_score', 0), 1))
            ws.cell(row=row, column=5, value=round(result.get('target_analysis', {}).get('probability_5x', 0), 1))
            ws.cell(row=row, column=6, value=str(result.get('rating', '')))
            ws.cell(row=row, column=7, value=round(result.get('volatility_analysis', {}).get('annual_volatility', 0), 1))
            ws.cell(row=row, column=8, value=round(result.get('risk_analysis', {}).get('sharpe_ratio', 0), 2))
            ws.cell(row=row, column=9, value=result.get('quality_level', ''))
            
            # Color based on rating
            rating = str(result.get('rating', ''))
            if 'STRONG BUY' in rating:
                fill = PatternFill(start_color="00FF00", end_color="00FF00", fill_type="solid")
            elif 'BUY' in rating:
                fill = PatternFill(start_color="90EE90", end_color="90EE90", fill_type="solid")
            elif 'HOLD' in rating:
                fill = PatternFill(start_color="FFFF00", end_color="FFFF00", fill_type="solid")
            elif 'STRONG SELL' in rating:
                fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
            elif 'SELL' in rating:
                fill = PatternFill(start_color="FFB6C1", end_color="FFB6C1", fill_type="solid")
            else:
                fill = None
            
            if fill:
                ws.cell(row=row, column=6).fill = fill
        
        # Adjust column widths
        ws.column_dimensions['A'].width = 6
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 10
        ws.column_dimensions['D'].width = 8
        ws.column_dimensions['E'].width = 10
        ws.column_dimensions['F'].width = 14
        ws.column_dimensions['G'].width = 12
        ws.column_dimensions['H'].width = 10
        ws.column_dimensions['I'].width = 12
    
    def _create_data_sheet(self, ws, all_results: List[Dict]):
        """Create detailed data sheet"""
        
        # Flatten all results
        rows = [self._flatten_result(r) for r in all_results]
        df = pd.DataFrame(rows)
        
        if 'composite_score' in df.columns:
            df = df.sort_values('composite_score', ascending=False)
        
        # Write headers
        for col, header in enumerate(df.columns, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = Font(bold=True)
            cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
            cell.font = Font(bold=True, color="FFFFFF")
        
        # Write data
        for row_idx, row_data in enumerate(df.values, 2):
            for col_idx, value in enumerate(row_data, 1):
                if pd.isna(value):
                    value = ''
                elif isinstance(value, float):
                    value = round(value, 4)
                ws.cell(row=row_idx, column=col_idx, value=value)
    
    def _create_top_picks_sheet(self, ws, all_results: List[Dict]):
        """Create top picks sheet with detailed info"""
        
        ws['A1'] = "TOP 10 STOCK PICKS"
        ws['A1'].font = Font(size=14, bold=True)
        
        sorted_results = sorted(
            all_results,
            key=lambda x: x.get('composite_score', 0),
            reverse=True
        )[:10]
        
        row = 3
        for i, result in enumerate(sorted_results, 1):
            ws.cell(row=row, column=1, value=f"#{i} - {result.get('stock', '')}").font = Font(bold=True, size=12)
            row += 1
            
            ws.cell(row=row, column=1, value="Rating:")
            ws.cell(row=row, column=2, value=str(result.get('rating', '')))
            row += 1
            
            ws.cell(row=row, column=1, value="Score:")
            ws.cell(row=row, column=2, value=f"{result.get('composite_score', 0):.1f}/100")
            row += 1
            
            ws.cell(row=row, column=1, value="Current Price:")
            ws.cell(row=row, column=2, value=f"N{result.get('current_price', 0):.2f}")
            row += 1
            
            ws.cell(row=row, column=1, value="5X Target:")
            ws.cell(row=row, column=2, value=f"N{result.get('target_price', 0):.2f}")
            row += 1
            
            ws.cell(row=row, column=1, value="5X Probability:")
            ws.cell(row=row, column=2, value=f"{result.get('target_analysis', {}).get('probability_5x', 0):.1f}%")
            row += 1
            
            trading = result.get('trading_levels', {})
            if trading:
                ws.cell(row=row, column=1, value="Entry Zone:")
                ws.cell(row=row, column=2, value=f"N{trading.get('entry_low', 0):.2f} - N{trading.get('entry_high', 0):.2f}")
                row += 1
                
                ws.cell(row=row, column=1, value="Stop Loss:")
                ws.cell(row=row, column=2, value=f"N{trading.get('stop_loss', 0):.2f}")
                row += 1
            
            row += 2  # Blank row between stocks
        
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 25
    
    def _create_statistics_sheet(self, ws, all_results: List[Dict]):
        """Create statistics summary sheet"""
        
        ws['A1'] = "ANALYSIS STATISTICS"
        ws['A1'].font = Font(size=14, bold=True)
        
        scores = [r.get('composite_score', 0) for r in all_results]
        probs = [r.get('target_analysis', {}).get('probability_5x', 0) for r in all_results]
        ratings = [str(r.get('rating', '')) for r in all_results]
        
        row = 3
        ws.cell(row=row, column=1, value="Score Statistics").font = Font(bold=True)
        row += 1
        ws.cell(row=row, column=1, value="Mean Score:")
        ws.cell(row=row, column=2, value=f"{np.mean(scores):.1f}")
        row += 1
        ws.cell(row=row, column=1, value="Median Score:")
        ws.cell(row=row, column=2, value=f"{np.median(scores):.1f}")
        row += 1
        ws.cell(row=row, column=1, value="Max Score:")
        ws.cell(row=row, column=2, value=f"{np.max(scores):.1f}")
        row += 1
        ws.cell(row=row, column=1, value="Min Score:")
        ws.cell(row=row, column=2, value=f"{np.min(scores):.1f}")
        row += 2
        
        ws.cell(row=row, column=1, value="5X Probability Statistics").font = Font(bold=True)
        row += 1
        ws.cell(row=row, column=1, value="Mean Probability:")
        ws.cell(row=row, column=2, value=f"{np.mean(probs):.1f}%")
        row += 1
        ws.cell(row=row, column=1, value="Stocks >10% prob:")
        ws.cell(row=row, column=2, value=sum(1 for p in probs if p > 10))
        row += 1
        ws.cell(row=row, column=1, value="Stocks >5% prob:")
        ws.cell(row=row, column=2, value=sum(1 for p in probs if p > 5))
        row += 2
        
        ws.cell(row=row, column=1, value="Rating Distribution").font = Font(bold=True)
        row += 1
        for rating in ['STRONG BUY', 'BUY', 'HOLD', 'SELL', 'STRONG SELL']:
            count = sum(1 for r in ratings if rating in r)
            ws.cell(row=row, column=1, value=f"{rating}:")
            ws.cell(row=row, column=2, value=count)
            ws.cell(row=row, column=3, value=f"({count/len(ratings)*100:.1f}%)")
            row += 1
        
        ws.column_dimensions['A'].width = 25
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 10
    
    def export_to_json(self, all_results: List[Dict],
                       filename: str = None) -> Optional[str]:
        """Export results to JSON file"""
        
        if not all_results:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        if filename is None:
            filename = f'analysis_results_{timestamp}.json'
        
        filepath = os.path.join(CONFIG.export_folder, filename)
        
        try:
            # Convert results to JSON-serializable format
            serializable_results = []
            
            for result in all_results:
                serializable = self._make_json_serializable(result)
                serializable_results.append(serializable)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(serializable_results, f, indent=2, default=str)
            
            self.exports_generated.append(filepath)
            logger.info(f"JSON exported to {filepath}")
            
            return filepath
            
        except Exception as e:
            logger.error(f"JSON export failed: {e}")
            return None
    
    def _make_json_serializable(self, obj):
        """Convert object to JSON-serializable format"""
        
        if isinstance(obj, dict):
            return {k: self._make_json_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._make_json_serializable(v) for v in obj]
        elif isinstance(obj, (np.integer, np.floating)):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, pd.Series):
            return obj.tolist()
        elif isinstance(obj, pd.DataFrame):
            return obj.to_dict()
        elif isinstance(obj, (datetime, pd.Timestamp)):
            return obj.isoformat()
        elif isinstance(obj, Enum):
            return str(obj)
        elif pd.isna(obj):
            return None
        else:
            return obj


# =============================================================================
# BACKTESTING MODULE
# =============================================================================

class Backtester:
    """
    Backtesting module to validate analysis strategy on historical data.
    
    Features:
    - Walk-forward analysis
    - Strategy performance metrics
    - Win rate calculation
    - Risk-adjusted returns
    """
    
    def __init__(self):
        self.backtest_results = {}
    
    def run_backtest(self, stock_name: str, 
                     df: pd.DataFrame,
                     lookback_period: int = 60,
                     holding_period: int = 63,
                     min_score: float = 55.0) -> Dict:
        """
        Run walk-forward backtest on a stock.
        
        Simulates what would have happened if we followed the
        scoring system to make buy decisions historically.
        
        Args:
            stock_name: Name of stock
            df: DataFrame with historical data
            lookback_period: Days to use for analysis
            holding_period: Days to hold after buy signal
            min_score: Minimum score to trigger buy
            
        Returns:
            Dictionary with backtest results
        """
        
        result = {
            'stock': stock_name,
            'success': False,
            'num_trades': 0,
            'winning_trades': 0,
            'losing_trades': 0,
            'win_rate': 0.0,
            'avg_return': 0.0,
            'total_return': 0.0,
            'max_return': 0.0,
            'min_return': 0.0,
            'sharpe_ratio': 0.0,
            'trades': []
        }
        
        if df is None or len(df) < lookback_period + holding_period + 20:
            result['error'] = 'Insufficient data for backtest'
            return result
        
        try:
            trades = []
            n = len(df)
            
            # Walk through history
            i = lookback_period
            while i < n - holding_period:
                # Get historical slice for analysis
                hist_df = df.iloc[i - lookback_period:i].copy().reset_index(drop=True)
                
                # Calculate a simplified score for this point
                score = self._calculate_historical_score(hist_df)
                
                if score >= min_score:
                    # Generate buy signal
                    entry_date = df['Date'].iloc[i]
                    entry_price = df['Close'].iloc[i]
                    
                    # Calculate exit
                    exit_idx = min(i + holding_period, n - 1)
                    exit_date = df['Date'].iloc[exit_idx]
                    exit_price = df['Close'].iloc[exit_idx]
                    
                    # Calculate return
                    trade_return = (exit_price / entry_price - 1) * 100
                    
                    trade = {
                        'entry_date': entry_date,
                        'entry_price': entry_price,
                        'exit_date': exit_date,
                        'exit_price': exit_price,
                        'score': score,
                        'return_pct': trade_return,
                        'holding_days': exit_idx - i
                    }
                    trades.append(trade)
                    
                    # Skip ahead to avoid overlapping trades
                    i = exit_idx + 1
                else:
                    i += 5  # Check every 5 days
            
            if len(trades) == 0:
                result['error'] = 'No trades generated'
                return result
            
            # Calculate statistics
            returns = [t['return_pct'] for t in trades]
            
            result['success'] = True
            result['num_trades'] = len(trades)
            result['winning_trades'] = sum(1 for r in returns if r > 0)
            result['losing_trades'] = sum(1 for r in returns if r <= 0)
            result['win_rate'] = result['winning_trades'] / len(trades) * 100
            result['avg_return'] = np.mean(returns)
            result['total_return'] = np.prod([1 + r/100 for r in returns]) * 100 - 100
            result['max_return'] = max(returns)
            result['min_return'] = min(returns)
            result['trades'] = trades
            
            # Sharpe-like ratio
            if np.std(returns) > 0:
                result['sharpe_ratio'] = np.mean(returns) / np.std(returns) * np.sqrt(252 / holding_period)
            
            self.backtest_results[stock_name] = result
            
        except Exception as e:
            result['error'] = str(e)
            logger.error(f"{stock_name}: Backtest failed - {e}")
        
        return result
    
    def _calculate_historical_score(self, df: pd.DataFrame) -> float:
        """
        Calculate a simplified score for historical data.
        Used for backtesting purposes.
        """
        
        if len(df) < 20:
            return 0.0
        
        score = 50.0  # Start neutral
        
        returns = df['Close'].pct_change().dropna()
        
        if len(returns) < 10:
            return score
        
        # Momentum component
        momentum_1m = (df['Close'].iloc[-1] / df['Close'].iloc[0] - 1) * 100
        if momentum_1m > 20:
            score += 15
        elif momentum_1m > 10:
            score += 10
        elif momentum_1m > 0:
            score += 5
        elif momentum_1m > -10:
            score += 0
        else:
            score -= 10
        
        # Volatility component
        vol = returns.std() * np.sqrt(252) * 100
        if 40 <= vol <= 100:
            score += 10
        elif 30 <= vol < 40 or 100 < vol <= 120:
            score += 5
        
        # Trend component
        if len(df) >= 20:
            ma_20 = df['Close'].rolling(20).mean().iloc[-1]
            current = df['Close'].iloc[-1]
            
            if current > ma_20:
                score += 10
            else:
                score -= 5
        
        # Up/down ratio
        up_days = (returns > 0.03).sum()
        down_days = (returns < -0.03).sum()
        
        if down_days > 0 and up_days / down_days > 1.5:
            score += 10
        elif down_days > 0 and up_days / down_days > 1.0:
            score += 5
        
        # RSI-like
        gains = returns[returns > 0].mean() if len(returns[returns > 0]) > 0 else 0
        losses = abs(returns[returns < 0].mean()) if len(returns[returns < 0]) > 0 else 0.001
        
        rs = gains / losses
        rsi = 100 - (100 / (1 + rs))
        
        if 40 <= rsi <= 60:
            score += 5
        elif 30 <= rsi < 40:
            score += 10  # Oversold opportunity
        elif rsi > 70:
            score -= 5  # Overbought
        
        return max(0, min(100, score))
    
    def run_portfolio_backtest(self, all_data: Dict[str, pd.DataFrame],
                                top_n: int = 5,
                                rebalance_period: int = 63) -> Dict:
        """
        Run portfolio-level backtest selecting top N stocks.
        
        Args:
            all_data: Dictionary of stock DataFrames
            top_n: Number of top stocks to hold
            rebalance_period: Days between rebalancing
            
        Returns:
            Portfolio backtest results
        """
        
        result = {
            'success': False,
            'total_return': 0.0,
            'annual_return': 0.0,
            'sharpe_ratio': 0.0,
            'max_drawdown': 0.0,
            'periods': []
        }
        
        if len(all_data) < top_n:
            result['error'] = 'Not enough stocks for portfolio'
            return result
        
        try:
            # Find common date range
            all_dates = set()
            for stock, df in all_data.items():
                if 'Date' in df.columns:
                    all_dates.update(df['Date'].tolist())
            
            if len(all_dates) == 0:
                result['error'] = 'No common dates found'
                return result
            
            sorted_dates = sorted(all_dates)
            
            portfolio_returns = []
            current_holdings = []
            
            # Walk through time
            for i in range(0, len(sorted_dates) - rebalance_period, rebalance_period):
                period_start = sorted_dates[i]
                period_end = sorted_dates[min(i + rebalance_period, len(sorted_dates) - 1)]
                
                # Score all stocks at this point
                stock_scores = []
                
                for stock, df in all_data.items():
                    # Get data up to period_start
                    mask = df['Date'] <= period_start
                    hist_df = df[mask].tail(60)
                    
                    if len(hist_df) >= 30:
                        score = self._calculate_historical_score(hist_df)
                        stock_scores.append((stock, score))
                
                # Select top N
                stock_scores.sort(key=lambda x: x[1], reverse=True)
                selected = stock_scores[:top_n]
                
                # Calculate period return for each selected stock
                period_returns = []
                
                for stock, _ in selected:
                    df = all_data[stock]
                    mask_start = df['Date'] == period_start
                    mask_end = df['Date'] == period_end
                    
                    if mask_start.any() and mask_end.any():
                        start_price = df.loc[mask_start, 'Close'].iloc[0]
                        end_price = df.loc[mask_end, 'Close'].iloc[0]
                        ret = (end_price / start_price - 1) * 100
                        period_returns.append(ret)
                
                if period_returns:
                    avg_return = np.mean(period_returns)
                    portfolio_returns.append(avg_return)
                    
                    result['periods'].append({
                        'start': str(period_start),
                        'end': str(period_end),
                        'holdings': [s[0] for s in selected],
                        'return': avg_return
                    })
            
            if portfolio_returns:
                result['success'] = True
                result['total_return'] = np.prod([1 + r/100 for r in portfolio_returns]) * 100 - 100
                result['annual_return'] = result['total_return'] / (len(portfolio_returns) * rebalance_period / 252)
                
                if np.std(portfolio_returns) > 0:
                    result['sharpe_ratio'] = np.mean(portfolio_returns) / np.std(portfolio_returns) * np.sqrt(4)  # Quarterly
                
                # Calculate drawdown
                cumulative = np.cumprod([1 + r/100 for r in portfolio_returns])
                running_max = np.maximum.accumulate(cumulative)
                drawdown = (cumulative - running_max) / running_max * 100
                result['max_drawdown'] = drawdown.min()
            
        except Exception as e:
            result['error'] = str(e)
            logger.error(f"Portfolio backtest failed: {e}")
        
        return result
    
    def generate_backtest_report(self, stock_name: str = None) -> Optional[str]:
        """Generate backtest report"""
        
        if stock_name:
            results = {stock_name: self.backtest_results.get(stock_name, {})}
        else:
            results = self.backtest_results
        
        if not results:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_file = os.path.join(CONFIG.backtest_folder, f'backtest_report_{timestamp}.txt')
        
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write("=" * 70 + "\n")
                f.write("BACKTEST RESULTS REPORT\n")
                f.write("=" * 70 + "\n\n")
                
                f.write(f"Report Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Stocks Backtested: {len(results)}\n\n")
                
                for stock, result in results.items():
                    f.write("-" * 50 + "\n")
                    f.write(f"STOCK: {stock}\n")
                    f.write("-" * 50 + "\n")
                    
                    if not result.get('success', False):
                        f.write(f"Error: {result.get('error', 'Unknown error')}\n\n")
                        continue
                    
                    f.write(f"Number of Trades: {result.get('num_trades', 0)}\n")
                    f.write(f"Winning Trades: {result.get('winning_trades', 0)}\n")
                    f.write(f"Losing Trades: {result.get('losing_trades', 0)}\n")
                    f.write(f"Win Rate: {result.get('win_rate', 0):.1f}%\n")
                    f.write(f"Average Return per Trade: {result.get('avg_return', 0):.2f}%\n")
                    f.write(f"Total Return: {result.get('total_return', 0):.2f}%\n")
                    f.write(f"Best Trade: {result.get('max_return', 0):.2f}%\n")
                    f.write(f"Worst Trade: {result.get('min_return', 0):.2f}%\n")
                    f.write(f"Sharpe Ratio: {result.get('sharpe_ratio', 0):.2f}\n")
                    f.write("\n")
                
                f.write("=" * 70 + "\n")
                f.write("Note: Past performance does not guarantee future results.\n")
                f.write("=" * 70 + "\n")
            
            logger.info(f"Backtest report saved to {report_file}")
            return report_file
            
        except Exception as e:
            logger.error(f"Backtest report failed: {e}")
            return None


# =============================================================================
# PORTFOLIO ANALYSIS
# =============================================================================

class PortfolioAnalyzer:
    """
    Portfolio-level analysis including:
    - Correlation analysis
    - Diversification scoring
    - Portfolio optimization suggestions
    - Risk contribution analysis
    """
    
    def __init__(self):
        self.correlation_matrix = None
        self.portfolio_metrics = {}
    
    def calculate_correlation_matrix(self, 
                                      stock_data: Dict[str, pd.DataFrame]) -> Optional[pd.DataFrame]:
        """
        Calculate correlation matrix for all stocks.
        
        Args:
            stock_data: Dictionary of stock DataFrames
            
        Returns:
            Correlation matrix DataFrame
        """
        
        if len(stock_data) < 2:
            return None
        
        try:
            # Build returns DataFrame
            returns_dict = {}
            
            for stock, df in stock_data.items():
                if 'Returns' in df.columns:
                    returns_dict[stock] = df.set_index('Date')['Returns']
                elif 'Close' in df.columns:
                    returns_dict[stock] = df.set_index('Date')['Close'].pct_change()
            
            if len(returns_dict) < 2:
                return None
            
            # Combine into single DataFrame
            returns_df = pd.DataFrame(returns_dict)
            
            # Calculate correlation
            self.correlation_matrix = returns_df.corr()
            
            return self.correlation_matrix
            
        except Exception as e:
            logger.error(f"Correlation calculation failed: {e}")
            return None
    
    def calculate_diversification_score(self,
                                         selected_stocks: List[str]) -> Dict:
        """
        Calculate diversification score for a portfolio.
        
        Lower average correlation = better diversification
        
        Args:
            selected_stocks: List of stock names
            
        Returns:
            Dictionary with diversification metrics
        """
        
        result = {
            'diversification_score': 0.0,
            'avg_correlation': 0.0,
            'max_correlation': 0.0,
            'min_correlation': 0.0,
            'highly_correlated_pairs': [],
            'recommendation': ''
        }
        
        if self.correlation_matrix is None or len(selected_stocks) < 2:
            result['recommendation'] = 'Insufficient data for diversification analysis'
            return result
        
        try:
            # Get correlation submatrix
            available_stocks = [s for s in selected_stocks if s in self.correlation_matrix.columns]
            
            if len(available_stocks) < 2:
                result['recommendation'] = 'Not enough stocks with correlation data'
                return result
            
            sub_corr = self.correlation_matrix.loc[available_stocks, available_stocks]
            
            # Get upper triangle (excluding diagonal)
            mask = np.triu(np.ones_like(sub_corr, dtype=bool), k=1)
            correlations = sub_corr.where(mask).stack()
            
            if len(correlations) == 0:
                return result
            
            result['avg_correlation'] = correlations.mean()
            result['max_correlation'] = correlations.max()
            result['min_correlation'] = correlations.min()
            
            # Diversification score (inverse of avg correlation)
            # 0 correlation = 100 score, 1 correlation = 0 score
            result['diversification_score'] = (1 - abs(result['avg_correlation'])) * 100
            
            # Find highly correlated pairs
            high_corr_threshold = 0.7
            for i, stock1 in enumerate(available_stocks):
                for stock2 in available_stocks[i+1:]:
                    corr = sub_corr.loc[stock1, stock2]
                    if abs(corr) > high_corr_threshold:
                        result['highly_correlated_pairs'].append({
                            'stock1': stock1,
                            'stock2': stock2,
                            'correlation': corr
                        })
            
            # Generate recommendation
            if result['diversification_score'] >= 70:
                result['recommendation'] = 'Good diversification - low correlation between holdings'
            elif result['diversification_score'] >= 50:
                result['recommendation'] = 'Moderate diversification - some correlation exists'
            else:
                result['recommendation'] = 'Poor diversification - consider replacing highly correlated stocks'
            
        except Exception as e:
            logger.error(f"Diversification calculation failed: {e}")
        
        return result
    
    def suggest_portfolio(self, all_results: List[Dict],
                          max_stocks: int = 5,
                          min_score: float = 50.0) -> Dict:
        """
        Suggest an optimal portfolio based on score and diversification.
        
        Args:
            all_results: List of analysis results
            max_stocks: Maximum stocks in portfolio
            min_score: Minimum score required
            
        Returns:
            Portfolio suggestion with metrics
        """
        
        result = {
            'suggested_stocks': [],
            'total_score': 0.0,
            'avg_score': 0.0,
            'diversification_score': 0.0,
            'avg_5x_probability': 0.0,
            'portfolio_metrics': {}
        }
        
        # Filter by minimum score
        eligible = [r for r in all_results if r.get('composite_score', 0) >= min_score]
        
        if len(eligible) == 0:
            result['recommendation'] = f'No stocks meet minimum score of {min_score}'
            return result
        
        # Sort by score
        sorted_results = sorted(eligible, key=lambda x: x.get('composite_score', 0), reverse=True)
        
        # Select top stocks
        selected = []
        selected_names = []
        
        for candidate in sorted_results:
            if len(selected) >= max_stocks:
                break
            
            stock_name = candidate.get('stock', '')
            
            # Check correlation with existing selections
            if self.correlation_matrix is not None and len(selected) > 0:
                max_corr = 0
                for existing in selected_names:
                    if stock_name in self.correlation_matrix.columns and existing in self.correlation_matrix.columns:
                        corr = abs(self.correlation_matrix.loc[stock_name, existing])
                        max_corr = max(max_corr, corr)
                
                # Skip if too correlated
                if max_corr > 0.8:
                    continue
            
            selected.append(candidate)
            selected_names.append(stock_name)
        
        if len(selected) == 0:
            result['recommendation'] = 'No suitable portfolio could be constructed'
            return result
        
        # Calculate portfolio metrics
        result['suggested_stocks'] = selected_names
        result['total_score'] = sum(r.get('composite_score', 0) for r in selected)
        result['avg_score'] = result['total_score'] / len(selected)
        result['avg_5x_probability'] = np.mean([
            r.get('target_analysis', {}).get('probability_5x', 0) for r in selected
        ])
        
        # Diversification score
        if len(selected_names) > 1:
            div = self.calculate_diversification_score(selected_names)
            result['diversification_score'] = div.get('diversification_score', 0)
        
        # Build portfolio details
        result['portfolio_metrics'] = {
            'num_stocks': len(selected),
            'min_score': min(r.get('composite_score', 0) for r in selected),
            'max_score': max(r.get('composite_score', 0) for r in selected),
            'stock_details': []
        }
        
        for r in selected:
            result['portfolio_metrics']['stock_details'].append({
                'stock': r.get('stock', ''),
                'score': r.get('composite_score', 0),
                'rating': str(r.get('rating', '')),
                'price': r.get('current_price', 0),
                'prob_5x': r.get('target_analysis', {}).get('probability_5x', 0),
                'weight': 100 / len(selected)  # Equal weight
            })
        
        return result
    
    def analyze_risk_contribution(self, 
                                   selected_stocks: List[str],
                                   stock_data: Dict[str, pd.DataFrame],
                                   weights: List[float] = None) -> Dict:
        """
        Analyze risk contribution of each stock to portfolio.
        
        Args:
            selected_stocks: List of stock names
            stock_data: Dictionary of stock DataFrames
            weights: Portfolio weights (default: equal weight)
            
        Returns:
            Risk contribution analysis
        """
        
        result = {
            'portfolio_volatility': 0.0,
            'individual_volatilities': {},
            'risk_contributions': {},
            'marginal_risk': {}
        }
        
        if len(selected_stocks) < 2:
            return result
        
        if weights is None:
            weights = [1/len(selected_stocks)] * len(selected_stocks)
        
        try:
            # Get returns
            returns_dict = {}
            for stock in selected_stocks:
                if stock in stock_data:
                    df = stock_data[stock]
                    if 'Returns' in df.columns:
                        returns_dict[stock] = df['Returns'].dropna()
            
            if len(returns_dict) < 2:
                return result
            
            # Align returns
            returns_df = pd.DataFrame(returns_dict).dropna()
            
            # Calculate covariance matrix
            cov_matrix = returns_df.cov() * 252  # Annualized
            
            # Individual volatilities
            for stock in selected_stocks:
                if stock in returns_df.columns:
                    result['individual_volatilities'][stock] = returns_df[stock].std() * np.sqrt(252) * 100
            
            # Portfolio volatility
            weights_array = np.array(weights)
            stocks_in_cov = [s for s in selected_stocks if s in cov_matrix.columns]
            
            if len(stocks_in_cov) >= 2:
                cov_sub = cov_matrix.loc[stocks_in_cov, stocks_in_cov].values
                w = weights_array[:len(stocks_in_cov)]
                w = w / w.sum()  # Normalize
                
                port_var = np.dot(w.T, np.dot(cov_sub, w))
                result['portfolio_volatility'] = np.sqrt(port_var) * 100
                
                # Marginal risk contribution
                marginal = np.dot(cov_sub, w) / np.sqrt(port_var)
                
                for i, stock in enumerate(stocks_in_cov):
                    result['marginal_risk'][stock] = marginal[i] * 100
                    result['risk_contributions'][stock] = (w[i] * marginal[i] / np.sqrt(port_var)) * 100
            
        except Exception as e:
            logger.error(f"Risk contribution analysis failed: {e}")
        
        return result
    
    def generate_correlation_heatmap(self, 
                                      output_path: str = None) -> Optional[str]:
        """Generate correlation heatmap chart"""
        
        if self.correlation_matrix is None:
            return None
        
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = os.path.join(CONFIG.charts_folder, f'correlation_heatmap_{timestamp}.png')
        
        try:
            fig, ax = plt.subplots(figsize=(12, 10))
            
            # Create heatmap
            mask = np.zeros_like(self.correlation_matrix, dtype=bool)
            mask[np.triu_indices_from(mask, k=1)] = True
            
            sns.heatmap(
                self.correlation_matrix,
                mask=mask,
                annot=True,
                fmt='.2f',
                cmap='RdYlGn_r',
                center=0,
                vmin=-1,
                vmax=1,
                square=True,
                linewidths=0.5,
                ax=ax
            )
            
            ax.set_title('Stock Correlation Matrix', fontsize=14, fontweight='bold')
            plt.tight_layout()
            
            plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close(fig)
            
            logger.info(f"Correlation heatmap saved to {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"Correlation heatmap failed: {e}")
            plt.close('all')
            return None


# =============================================================================
# CREATE GLOBAL INSTANCES
# =============================================================================

data_exporter = DataExporter()
backtester = Backtester()
portfolio_analyzer = PortfolioAnalyzer()

# =============================================================================
# MAIN ANALYSIS PIPELINE
# =============================================================================

class AnalysisPipeline:
    """
    Main analysis pipeline that orchestrates all components.
    
    This is the primary interface for running the complete analysis.
    """
    
    def __init__(self, config: AnalysisConfig = None):
        """
        Initialize the analysis pipeline.
        
        Args:
            config: Custom configuration (uses global CONFIG if None)
        """
        self.config = config or CONFIG
        self.data_loader = DataLoader()
        self.scorer = FiveXScorer()
        self.report_generator = ReportGenerator()
        self.chart_generator = ChartGenerator()
        self.data_exporter = DataExporter()
        self.backtester = Backtester()
        self.portfolio_analyzer = PortfolioAnalyzer()
        
        self.all_results = []
        self.analysis_summary = {}
        self.start_time = None
        self.end_time = None
    
    def run_full_analysis(self, 
                          stocks: List[str] = None,
                          generate_reports: bool = True,
                          generate_charts: bool = True,
                          export_results: bool = True,
                          run_backtests: bool = False,
                          show_progress: bool = True) -> Dict:
        """
        Run complete analysis pipeline.
        
        Args:
            stocks: List of stock names (None = all available)
            generate_reports: Generate text reports
            generate_charts: Generate chart images
            export_results: Export to CSV/Excel
            run_backtests: Run backtesting
            show_progress: Show progress indicators
            
        Returns:
            Dictionary with analysis summary
        """
        
        self.start_time = datetime.now()
        logger.section("5X PENNY STOCK HUNTER - ANALYSIS STARTED")
        
        logger.info(f"Target: {self.config.target_multiplier}X in {self.config.target_months} months")
        logger.info(f"Price Range: {format_currency(self.config.min_price)} - {format_currency(self.config.max_price)}")
        logger.info(f"Minimum Data: {self.config.min_data_days} trading days")
        
        # === STEP 1: LOAD DATA ===
        logger.subsection("Step 1: Loading Stock Data")
        
        if stocks is None:
            stocks = self.data_loader.get_stock_list()
        
        if len(stocks) == 0:
            logger.error(f"No stock files found in '{self.config.data_folder}'")
            logger.info("Please add CSV files to the data folder and try again.")
            return self._create_empty_summary("No data files found")
        
        logger.info(f"Found {len(stocks)} stock files")
        
        # Load all stocks
        loaded_data = {}
        for i, stock in enumerate(stocks, 1):
            if show_progress:
                logger.progress(i, len(stocks), stock)
            
            df = self.data_loader.load_stock(stock)
            if df is not None:
                loaded_data[stock] = df
        
        if len(loaded_data) == 0:
            logger.error("No stocks could be loaded successfully")
            return self._create_empty_summary("All data loading failed")
        
        logger.info(f"Successfully loaded {len(loaded_data)}/{len(stocks)} stocks")
        
        # === STEP 2: ANALYZE STOCKS ===
        logger.subsection("Step 2: Analyzing Stocks")
        
        self.all_results = []
        analyzed_count = 0
        failed_count = 0
        
        for i, (stock, df) in enumerate(loaded_data.items(), 1):
            if show_progress:
                logger.progress(i, len(loaded_data), stock)
            
            quality = self.data_loader.get_quality_report(stock)
            result = self.scorer.analyze_stock(stock, df, quality)
            
            if result:
                self.all_results.append(result)
                analyzed_count += 1
            else:
                failed_count += 1
        
        if len(self.all_results) == 0:
            logger.error("No stocks passed analysis")
            return self._create_empty_summary("All analysis failed")
        
        logger.info(f"Analyzed {analyzed_count} stocks ({failed_count} failed)")
        
        # Sort by score
        self.all_results = sorted(
            self.all_results,
            key=lambda x: x.get('composite_score', 0),
            reverse=True
        )
        
        # === STEP 3: GENERATE REPORTS ===
        if generate_reports:
            logger.subsection("Step 3: Generating Reports")
            
            for i, result in enumerate(self.all_results, 1):
                if show_progress:
                    logger.progress(i, len(self.all_results), result.get('stock', ''))
                
                self.report_generator.generate_stock_report(result)
            
            # Master summary
            self.report_generator.generate_summary_report(self.all_results)
            
            logger.info(f"Generated {len(self.all_results)} individual reports + master summary")
        
        # === STEP 4: GENERATE CHARTS ===
        if generate_charts and self.config.generate_charts:
            logger.subsection("Step 4: Generating Charts")
            
            for i, result in enumerate(self.all_results, 1):
                stock = result.get('stock', '')
                if show_progress:
                    logger.progress(i, len(self.all_results), stock)
                
                if stock in loaded_data:
                    self.chart_generator.generate_stock_charts(
                        stock, loaded_data[stock], result
                    )
            
            # Comparison chart
            if len(self.all_results) > 1:
                self.chart_generator.generate_comparison_chart(self.all_results)
            
            logger.info(f"Generated charts for {len(self.all_results)} stocks")
        
        # === STEP 5: EXPORT RESULTS ===
        if export_results:
            logger.subsection("Step 5: Exporting Results")
            
            self.data_exporter.export_to_csv(self.all_results)
            
            if self.config.generate_excel and EXCEL_AVAILABLE:
                self.data_exporter.export_to_excel(self.all_results)
            
            self.data_exporter.export_to_json(self.all_results)
            
            logger.info("Exported results to CSV, Excel, and JSON")
        
        # === STEP 6: PORTFOLIO ANALYSIS ===
        logger.subsection("Step 6: Portfolio Analysis")
        
        # Calculate correlations
        self.portfolio_analyzer.calculate_correlation_matrix(loaded_data)
        
        # Generate correlation heatmap
        if len(loaded_data) >= 3:
            self.portfolio_analyzer.generate_correlation_heatmap()
        
        # Suggest portfolio
        portfolio_suggestion = self.portfolio_analyzer.suggest_portfolio(
            self.all_results,
            max_stocks=5,
            min_score=50.0
        )
        
        logger.info(f"Portfolio suggestion: {portfolio_suggestion.get('suggested_stocks', [])}")
        
        # === STEP 7: BACKTESTING (Optional) ===
        if run_backtests:
            logger.subsection("Step 7: Backtesting")
            
            for stock, df in loaded_data.items():
                if len(df) >= 200:  # Need enough data for backtest
                    self.backtester.run_backtest(stock, df)
            
            self.backtester.generate_backtest_report()
            
            # Portfolio backtest
            if len(loaded_data) >= 5:
                portfolio_backtest = self.backtester.run_portfolio_backtest(loaded_data)
                logger.info(f"Portfolio backtest total return: {portfolio_backtest.get('total_return', 0):.1f}%")
        
        # === FINALIZE ===
        self.end_time = datetime.now()
        duration = (self.end_time - self.start_time).total_seconds()
        
        # Create summary
        self.analysis_summary = self._create_summary(
            loaded_data, portfolio_suggestion, duration
        )
        
        # Save log
        logger.save()
        
        # Print final summary
        self._print_final_summary()
        
        return self.analysis_summary
    
    def _create_empty_summary(self, reason: str) -> Dict:
        """Create empty summary when analysis fails"""
        return {
            'success': False,
            'reason': reason,
            'stocks_analyzed': 0,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
    
    def _create_summary(self, loaded_data: Dict, 
                        portfolio_suggestion: Dict,
                        duration: float) -> Dict:
        """Create analysis summary"""
        
        scores = [r.get('composite_score', 0) for r in self.all_results]
        probs = [r.get('target_analysis', {}).get('probability_5x', 0) for r in self.all_results]
        ratings = [str(r.get('rating', '')) for r in self.all_results]
        
        return {
            'success': True,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'duration_seconds': duration,
            
            # Counts
            'stocks_found': len(self.data_loader.get_stock_list()),
            'stocks_loaded': len(loaded_data),
            'stocks_analyzed': len(self.all_results),
            
            # Score statistics
            'score_stats': {
                'mean': np.mean(scores) if scores else 0,
                'median': np.median(scores) if scores else 0,
                'max': max(scores) if scores else 0,
                'min': min(scores) if scores else 0,
                'std': np.std(scores) if scores else 0
            },
            
            # Probability statistics
            'probability_stats': {
                'mean': np.mean(probs) if probs else 0,
                'above_10pct': sum(1 for p in probs if p > 10),
                'above_5pct': sum(1 for p in probs if p > 5)
            },
            
            # Rating distribution
            'rating_distribution': {
                'STRONG BUY': sum(1 for r in ratings if 'STRONG BUY' in r),
                'BUY': sum(1 for r in ratings if r == 'BUY'),
                'HOLD': sum(1 for r in ratings if 'HOLD' in r),
                'SELL': sum(1 for r in ratings if r == 'SELL'),
                'STRONG SELL': sum(1 for r in ratings if 'STRONG SELL' in r)
            },
            
            # Top stocks
            'top_5_stocks': [
                {
                    'stock': r.get('stock', ''),
                    'score': r.get('composite_score', 0),
                    'rating': str(r.get('rating', '')),
                    'price': r.get('current_price', 0),
                    'prob_5x': r.get('target_analysis', {}).get('probability_5x', 0)
                }
                for r in self.all_results[:5]
            ],
            
            # Portfolio suggestion
            'portfolio_suggestion': portfolio_suggestion,
            
            # Files generated
            'reports_generated': len(self.report_generator.reports_generated),
            'charts_generated': len(self.chart_generator.charts_generated),
            'exports_generated': len(self.data_exporter.exports_generated)
        }
    
    def _print_final_summary(self):
        """Print final analysis summary to console"""
        
        logger.section("ANALYSIS COMPLETE")
        
        print(f"\n{'='*70}")
        print("RESULTS SUMMARY")
        print(f"{'='*70}\n")
        
        print(f"Stocks Analyzed: {len(self.all_results)}")
        print(f"Duration: {self.analysis_summary.get('duration_seconds', 0):.1f} seconds")
        print()
        
        # Rating distribution
        ratings = self.analysis_summary.get('rating_distribution', {})
        print("Rating Distribution:")
        for rating, count in ratings.items():
            if count > 0:
                print(f"  {rating}: {count}")
        print()
        
        # Top 5 stocks
        print("TOP 5 STOCKS:")
        print("-" * 60)
        print(f"{'Rank':<5}{'Stock':<15}{'Price':>10}{'Score':>8}{'5X Prob':>10}{'Rating':<15}")
        print("-" * 60)
        
        for i, result in enumerate(self.all_results[:5], 1):
            stock = result.get('stock', '')[:14]
            price = result.get('current_price', 0)
            score = result.get('composite_score', 0)
            prob = result.get('target_analysis', {}).get('probability_5x', 0)
            rating = str(result.get('rating', ''))
            
            print(f"{i:<5}{stock:<15}{price:>10.2f}{score:>8.1f}{prob:>9.1f}%{rating:<15}")
        
        print("-" * 60)
        print()
        
        # Portfolio suggestion
        portfolio = self.analysis_summary.get('portfolio_suggestion', {})
        if portfolio.get('suggested_stocks'):
            print("SUGGESTED PORTFOLIO:")
            print(f"  Stocks: {', '.join(portfolio['suggested_stocks'])}")
            print(f"  Average Score: {portfolio.get('avg_score', 0):.1f}")
            print(f"  Diversification: {portfolio.get('diversification_score', 0):.1f}")
            print()
        
        # Files
        print("FILES GENERATED:")
        print(f"  Reports: {self.analysis_summary.get('reports_generated', 0)} (in '{self.config.analysis_folder}/')")
        print(f"  Charts: {self.analysis_summary.get('charts_generated', 0)} (in '{self.config.charts_folder}/')")
        print(f"  Exports: {self.analysis_summary.get('exports_generated', 0)} (in '{self.config.export_folder}/')")
        print()
        
        print("NEXT STEPS:")
        print("  1. Review master_summary_*.txt for overall analysis")
        print("  2. Check individual stock reports for detailed analysis")
        print("  3. Examine charts for visual confirmation")
        print("  4. Focus on STRONG BUY and BUY rated stocks")
        print("  5. Always use stop-losses when trading")
        print()
        
        print(f"{'='*70}")
        print("DISCLAIMER: This is not financial advice. Only invest what you")
        print("can afford to lose. Always do your own research.")
        print(f"{'='*70}\n")
    
    def get_results(self) -> List[Dict]:
        """Get all analysis results"""
        return self.all_results
    
    def get_summary(self) -> Dict:
        """Get analysis summary"""
        return self.analysis_summary
    
    def get_top_stocks(self, n: int = 10) -> List[Dict]:
        """Get top N stocks by score"""
        return self.all_results[:n]
    
    def get_stock_result(self, stock_name: str) -> Optional[Dict]:
        """Get result for a specific stock"""
        for result in self.all_results:
            if result.get('stock') == stock_name:
                return result
        return None
    
    def analyze_single_stock(self, stock_name: str,
                              generate_report: bool = True,
                              generate_chart: bool = True) -> Optional[Dict]:
        """
        Analyze a single stock.
        
        Args:
            stock_name: Name of stock to analyze
            generate_report: Generate text report
            generate_chart: Generate chart
            
        Returns:
            Analysis result dictionary or None
        """
        
        logger.info(f"Analyzing single stock: {stock_name}")
        
        # Load data
        df = self.data_loader.load_stock(stock_name)
        
        if df is None:
            logger.error(f"{stock_name}: Could not load data")
            return None
        
        # Get quality report
        quality = self.data_loader.get_quality_report(stock_name)
        
        # Analyze
        result = self.scorer.analyze_stock(stock_name, df, quality)
        
        if result is None:
            logger.error(f"{stock_name}: Analysis failed")
            return None
        
        # Generate outputs
        if generate_report:
            self.report_generator.generate_stock_report(result)
        
        if generate_chart:
            self.chart_generator.generate_stock_charts(stock_name, df, result)
        
        logger.info(f"{stock_name}: Score = {result.get('composite_score', 0):.1f}, Rating = {result.get('rating', '')}")
        
        return result


# =============================================================================
# QUICK START FUNCTIONS
# =============================================================================

def quick_analyze(stock_name: str = None) -> Union[Dict, List[Dict]]:
    """
    Quick analysis function for single stock or all stocks.
    
    Args:
        stock_name: Stock name (None = analyze all)
        
    Returns:
        Analysis result(s)
    """
    
    pipeline = AnalysisPipeline()
    
    if stock_name:
        return pipeline.analyze_single_stock(stock_name)
    else:
        pipeline.run_full_analysis()
        return pipeline.get_results()


def get_top_picks(n: int = 5) -> List[Dict]:
    """
    Get top N stock picks.
    
    Args:
        n: Number of stocks to return
        
    Returns:
        List of top stock results
    """
    
    pipeline = AnalysisPipeline()
    pipeline.run_full_analysis(
        generate_reports=False,
        generate_charts=False,
        export_results=False,
        show_progress=False
    )
    
    return pipeline.get_top_stocks(n)


def create_sample_config() -> str:
    """
    Create sample configuration file.
    
    Returns:
        Path to created config file
    """
    
    config_path = os.path.join(CONFIG.results_folder, 'sample_config.json')
    CONFIG.save_to_file(config_path)
    print(f"Sample configuration saved to: {config_path}")
    return config_path


def show_help():
    """Display help information"""
    
    help_text = """
================================================================================
5X PENNY STOCK HUNTER PRO - HELP
================================================================================

QUICK START:
-----------
1. Place your CSV files in the 'stock_data' folder
2. Run the script: python penny_stock_analyzer.py
3. Check results in the output folders

CSV FILE FORMAT:
---------------
Required columns: Date, Close (or Price)
Optional columns: Open, High, Low, Volume

Example:
    Date,Open,High,Low,Close,Volume
    01/01/2024,1.50,1.60,1.45,1.55,100000
    02/01/2024,1.55,1.70,1.52,1.68,150000

COMMAND LINE OPTIONS:
--------------------
python penny_stock_analyzer.py                  # Analyze all stocks
python penny_stock_analyzer.py --stock ABC      # Analyze single stock
python penny_stock_analyzer.py --no-charts      # Skip chart generation
python penny_stock_analyzer.py --backtest       # Include backtesting
python penny_stock_analyzer.py --help           # Show this help

OUTPUT FOLDERS:
--------------
stock_data/      - Place your CSV files here
5x_results/      - Summary reports and quick reference
5x_charts/       - Generated charts
stock_analysis/  - Detailed individual stock reports
exports/         - CSV, Excel, and JSON exports
backtests/       - Backtest results

CONFIGURATION:
-------------
Edit the CONFIG object in the script to customize:
- Target multiplier (default: 5.0)
- Price range (default: N0.10 - N50.00)
- Minimum data days (default: 20)
- Technical indicator periods
- Scoring weights

SCORING WEIGHTS:
---------------
- Probability Score: 30%
- Growth Score: 25%
- Volatility Score: 20%
- Momentum Score: 15%
- Risk Score: 10%

RATINGS:
-------
70+ : STRONG BUY
55-69: BUY
40-54: HOLD
25-39: SELL
<25 : STRONG SELL

================================================================================
DISCLAIMER: This tool is for educational purposes only. It is NOT financial
advice. Always do your own research and only invest money you can afford to
lose completely. Past performance does not guarantee future results.
================================================================================
"""
    print(help_text)


# =============================================================================
# COMMAND LINE INTERFACE
# =============================================================================

def parse_arguments():
    """Parse command line arguments"""
    
    import argparse
    
    parser = argparse.ArgumentParser(
        description='5X Penny Stock Hunter Pro - Analyze penny stocks for 5x potential',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python penny_stock_analyzer.py                  # Analyze all stocks
  python penny_stock_analyzer.py --stock ABC      # Analyze single stock
  python penny_stock_analyzer.py --no-charts      # Skip chart generation
  python penny_stock_analyzer.py --backtest       # Include backtesting
        """
    )
    
    parser.add_argument(
        '--stock', '-s',
        type=str,
        help='Analyze a single stock (stock name without .csv)'
    )
    
    parser.add_argument(
        '--no-charts',
        action='store_true',
        help='Skip chart generation'
    )
    
    parser.add_argument(
        '--no-reports',
        action='store_true',
        help='Skip report generation'
    )
    
    parser.add_argument(
        '--no-export',
        action='store_true',
        help='Skip exporting to CSV/Excel'
    )
    
    parser.add_argument(
        '--backtest',
        action='store_true',
        help='Run backtesting analysis'
    )
    
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Quiet mode (minimal output)'
    )
    
    parser.add_argument(
        '--config',
        type=str,
        help='Path to custom configuration file'
    )
    
    parser.add_argument(
        '--create-config',
        action='store_true',
        help='Create sample configuration file'
    )
    
    parser.add_argument(
        '--min-data',
        type=int,
        default=20,
        help='Minimum trading days required (default: 20)'
    )
    
    parser.add_argument(
        '--target',
        type=float,
        default=5.0,
        help='Target return multiplier (default: 5.0 for 5x)'
    )
    
    parser.add_argument(
        '--max-price',
        type=float,
        default=50.0,
        help='Maximum stock price to consider (default: 50.0)'
    )
    
    return parser.parse_args()


def main():
    """Main entry point"""
    
    # Print banner
    print("\n" + "=" * 70)
    print("  5X PENNY STOCK HUNTER PRO - ULTIMATE EDITION")
    print("  Nigerian Penny Stock Analysis Tool")
    print("=" * 70)
    
    # Parse arguments
    try:
        args = parse_arguments()
    except SystemExit:
        return
    
    # Handle special commands
    if hasattr(args, 'create_config') and args.create_config:
        create_sample_config()
        return
    
    # Update configuration from arguments
    if hasattr(args, 'min_data'):
        CONFIG.min_data_days = args.min_data
    
    if hasattr(args, 'target'):
        CONFIG.target_multiplier = args.target
    
    if hasattr(args, 'max_price'):
        CONFIG.max_price = args.max_price
    
    if hasattr(args, 'quiet') and args.quiet:
        CONFIG.verbose = False
    
    # Load custom configuration if provided
    if hasattr(args, 'config') and args.config:
        if os.path.exists(args.config):
            try:
                custom_config = AnalysisConfig.load_from_file(args.config)
                print(f"Loaded configuration from: {args.config}")
            except Exception as e:
                print(f"Error loading config: {e}")
                return
        else:
            print(f"Configuration file not found: {args.config}")
            return
    
    # Setup folders
    setup_folders()
    
    # Check for data files
    data_folder = CONFIG.data_folder
    if not os.path.exists(data_folder):
        os.makedirs(data_folder)
        print(f"\nCreated data folder: {data_folder}")
        print("Please add your CSV files to this folder and run again.")
        print("\nExpected CSV format:")
        print("  Date,Open,High,Low,Close,Volume")
        print("  01/01/2024,1.50,1.60,1.45,1.55,100000")
        return
    
    csv_files = [f for f in os.listdir(data_folder) if f.lower().endswith('.csv')]
    
    if len(csv_files) == 0:
        print(f"\nNo CSV files found in '{data_folder}'")
        print("Please add your stock data CSV files and run again.")
        print("\nExpected format: STOCKNAME.csv")
        print("  Date,Close (minimum required)")
        print("  Date,Open,High,Low,Close,Volume (recommended)")
        return
    
    print(f"\nFound {len(csv_files)} stock files in '{data_folder}'")
    
    # Create pipeline
    pipeline = AnalysisPipeline()
    
    # Run analysis
    if hasattr(args, 'stock') and args.stock:
        # Single stock analysis
        print(f"\nAnalyzing single stock: {args.stock}")
        
        result = pipeline.analyze_single_stock(
            args.stock,
            generate_report=not (hasattr(args, 'no_reports') and args.no_reports),
            generate_chart=not (hasattr(args, 'no_charts') and args.no_charts)
        )
        
        if result:
            print(f"\n{'='*50}")
            print(f"RESULT: {args.stock}")
            print(f"{'='*50}")
            print(f"Score: {result.get('composite_score', 0):.1f}/100")
            print(f"Rating: {result.get('rating', '')}")
            print(f"Current Price: {format_currency(result.get('current_price', 0))}")
            print(f"5X Target: {format_currency(result.get('target_price', 0))}")
            print(f"5X Probability: {result.get('target_analysis', {}).get('probability_5x', 0):.1f}%")
            print(f"{'='*50}")
        else:
            print(f"\nAnalysis failed for {args.stock}")
    
    else:
        # Full analysis
        pipeline.run_full_analysis(
            generate_reports=not (hasattr(args, 'no_reports') and args.no_reports),
            generate_charts=not (hasattr(args, 'no_charts') and args.no_charts),
            export_results=not (hasattr(args, 'no_export') and args.no_export),
            run_backtests=hasattr(args, 'backtest') and args.backtest,
            show_progress=True
        )
    
    print("\nAnalysis complete. Check output folders for results.")
    print("Thank you for using 5X Penny Stock Hunter Pro!")


# =============================================================================
# ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nAnalysis interrupted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\n\nUnexpected error: {e}")
        print("Please check your data files and try again.")
        logger.error(f"Fatal error: {e}")
        logger.error(traceback.format_exc())
        logger.save()
        sys.exit(1)