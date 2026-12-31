"""
🔥 5X PENNY STOCK HUNTER PRO - ENHANCED VERSION (CORRECTED)
============================================================
TARGET: 5x in 12 months (more feasible than 10x)
OUTPUT: Detailed text reports + comprehensive charts
WINDOWS COMPATIBLE: No emojis in text files

FIXES APPLIED:
- Removed duplicate imports
- Fixed incomplete dictionary returns
- Fixed dead code for 'Change' column
- Added division by zero protection
- Fixed matplotlib style compatibility
- Added edge case handling
- Fixed unsafe string operations
- Enhanced error handling throughout

IMPROVEMENTS:
- Better data validation
- More robust Monte Carlo simulation
- Enhanced logging and progress tracking
- Improved risk metrics
- Better chart generation
- CSV export of results
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import os
import json
from typing import Dict, List, Tuple, Optional
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

# Set matplotlib style with fallback options
def set_plot_style():
    """Set matplotlib style with multiple fallback options"""
    styles_to_try = [
        'seaborn-v0_8-darkgrid',
        'seaborn-darkgrid', 
        'seaborn',
        'ggplot',
        'default'
    ]
    
    for style in styles_to_try:
        try:
            plt.style.use(style)
            break
        except OSError:
            continue
    
    # Set color palette
    try:
        sns.set_palette("husl")
    except Exception:
        pass

set_plot_style()

# ============================================================================
# CONFIGURATION - UPDATED FOR 5X TARGET
# ============================================================================

CONFIG = {
    'target_multiplier': 5.0,
    'target_months': 12,
    'max_price': 50.0,
    'min_price': 0.10,
    'min_volume': 100_000,
    'min_data_days': 60,
    'simulations': 2000,
    'trading_days_per_year': 252,
    'data_folder': 'stock_data',
    'results_folder': '5x_results',
    'charts_folder': '5x_charts',
    'analysis_folder': 'stock_analysis',
    'log_file': 'analysis_log.txt'
}

# Create folders if they don't exist
for folder in [CONFIG['data_folder'], CONFIG['results_folder'], 
               CONFIG['charts_folder'], CONFIG['analysis_folder']]:
    os.makedirs(folder, exist_ok=True)

# ============================================================================
# LOGGING UTILITY
# ============================================================================

class Logger:
    """Simple logging utility for tracking analysis progress"""
    
    def __init__(self, log_file: str = None):
        self.log_file = log_file or os.path.join(CONFIG['results_folder'], CONFIG['log_file'])
        self.logs = []
    
    def log(self, message: str, level: str = "INFO"):
        """Log a message with timestamp"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] [{level}] {message}"
        self.logs.append(log_entry)
        
        if level == "ERROR":
            print(f"   [ERROR] {message}")
        elif level == "WARNING":
            print(f"   [WARNING] {message}")
    
    def save(self):
        """Save logs to file"""
        try:
            with open(self.log_file, 'w', encoding='utf-8') as f:
                f.write("5X PENNY STOCK HUNTER - ANALYSIS LOG\n")
                f.write("=" * 60 + "\n\n")
                for log in self.logs:
                    f.write(log + "\n")
        except Exception as e:
            print(f"Could not save log file: {e}")

# Global logger instance
logger = Logger()

# ============================================================================
# ENHANCED DATA LOADER WITH BETTER VALIDATION
# ============================================================================

def load_stock_data(stock_name: str) -> Optional[pd.DataFrame]:
    """
    Load and validate stock data with comprehensive error handling.
    
    Args:
        stock_name: Name of the stock (without .csv extension)
        
    Returns:
        DataFrame with cleaned stock data or None if loading fails
    """
    
    csv_path = os.path.join(CONFIG['data_folder'], f"{stock_name}.csv")
    
    if not os.path.exists(csv_path):
        logger.log(f"{stock_name}: CSV file not found", "ERROR")
        return None
    
    try:
        # Try different encodings
        encodings_to_try = ['utf-8', 'latin-1', 'cp1252', 'iso-8859-1']
        df = None
        
        for encoding in encodings_to_try:
            try:
                df = pd.read_csv(csv_path, encoding=encoding)
                break
            except UnicodeDecodeError:
                continue
        
        if df is None:
            logger.log(f"{stock_name}: Could not decode file with any encoding", "ERROR")
            return None
        
        # Clean column names (strip whitespace)
        df.columns = df.columns.str.strip()
        
        # Standardize column names with comprehensive mapping
        column_mapping = {
            # Price columns
            'Price': 'Close',
            'price': 'Close',
            'Close Price': 'Close',
            'Last Price': 'Close',
            'Last': 'Close',
            'Adj Close': 'Close',
            'Adj. Close': 'Close',
            # Volume columns
            'Vol.': 'Volume',
            'Vol': 'Volume',
            'VOLUME': 'Volume',
            'Turnover': 'Volume',
            # Date columns
            'DATE': 'Date',
            'date': 'Date',
            'Time': 'Date',
            # Other columns
            'Change %': 'Change_Pct',
            'Change_Pct': 'Change_Pct',
            'Change % ': 'Change_Pct',
            '% Change': 'Change_Pct'
        }
        
        for old_col, new_col in column_mapping.items():
            if old_col in df.columns and new_col not in df.columns:
                df[new_col] = df[old_col]
        
        # Find date column if not found
        if 'Date' not in df.columns:
            date_cols = [col for col in df.columns if 'date' in col.lower() or 'time' in col.lower()]
            if date_cols:
                df['Date'] = df[date_cols[0]]
            else:
                # Try first column as date
                first_col = df.columns[0]
                try:
                    pd.to_datetime(df[first_col].iloc[0])
                    df['Date'] = df[first_col]
                except:
                    logger.log(f"{stock_name}: No date column found", "ERROR")
                    return None
        
        # Find price column if not found
        if 'Close' not in df.columns:
            price_cols = [col for col in df.columns if any(x in col.lower() for x in ['price', 'close', 'last'])]
            if price_cols:
                df['Close'] = df[price_cols[0]]
            else:
                # Try to find a numeric column
                numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
                if numeric_cols:
                    df['Close'] = df[numeric_cols[0]]
                else:
                    logger.log(f"{stock_name}: No price column found", "ERROR")
                    return None
        
        # Parse dates with multiple format attempts
        date_formats = [
            '%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d', '%Y/%m/%d',
            '%d-%m-%Y', '%d.%m.%Y', '%Y%m%d'
        ]
        
        date_parsed = False
        for fmt in date_formats:
            try:
                df['Date'] = pd.to_datetime(df['Date'], format=fmt)
                date_parsed = True
                break
            except:
                continue
        
        if not date_parsed:
            try:
                df['Date'] = pd.to_datetime(df['Date'], dayfirst=True)
            except:
                try:
                    df['Date'] = pd.to_datetime(df['Date'], format='mixed')
                except:
                    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        
        # Clean numeric columns
        numeric_cols = ['Open', 'High', 'Low', 'Close', 'Volume']
        for col in numeric_cols:
            if col in df.columns:
                if df[col].dtype == 'object':
                    # Remove commas and other non-numeric characters
                    df[col] = df[col].astype(str).str.replace(',', '').str.strip()
                df[col] = pd.to_numeric(df[col], errors='coerce')
        
        # Handle Change_Pct column separately (fix for dead code issue)
        if 'Change_Pct' in df.columns:
            if df['Change_Pct'].dtype == 'object':
                df['Change_Pct'] = df['Change_Pct'].astype(str).str.replace('%', '').str.replace(',', '').str.strip()
                df['Change_Pct'] = pd.to_numeric(df['Change_Pct'], errors='coerce')
        
        # Handle Volume suffixes (K, M, B)
        if 'Volume' in df.columns:
            def convert_volume(val):
                if pd.isna(val):
                    return np.nan
                if isinstance(val, (int, float)):
                    return val
                if isinstance(val, str):
                    val = val.strip().replace(',', '')
                    if val == '' or val == '-':
                        return np.nan
                    try:
                        if 'B' in val.upper():
                            return float(val.upper().replace('B', '')) * 1_000_000_000
                        elif 'M' in val.upper():
                            return float(val.upper().replace('M', '')) * 1_000_000
                        elif 'K' in val.upper():
                            return float(val.upper().replace('K', '')) * 1_000
                        else:
                            return float(val)
                    except ValueError:
                        return np.nan
                return val
            
            # Only apply conversion if Volume has string values
            if df['Volume'].dtype == 'object':
                df['Volume'] = df['Volume'].apply(convert_volume)
            df['Volume'] = pd.to_numeric(df['Volume'], errors='coerce')
        
        # Sort by date (ascending)
        df = df.sort_values('Date')
        
        # Remove rows with missing essential data
        df = df.dropna(subset=['Close', 'Date'])
        
        # Remove rows with zero or negative prices
        df = df[df['Close'] > 0]
        
        # Reset index
        df = df.reset_index(drop=True)
        
        # Calculate returns (with safety check for division by zero)
        df['Returns'] = df['Close'].pct_change()
        
        # Calculate log returns safely
        df['Log_Returns'] = np.where(
            (df['Close'] > 0) & (df['Close'].shift(1) > 0),
            np.log(df['Close'] / df['Close'].shift(1)),
            np.nan
        )
        
        # Calculate moving averages
        if len(df) >= 20:
            df['MA_20'] = df['Close'].rolling(window=20, min_periods=1).mean()
        if len(df) >= 50:
            df['MA_50'] = df['Close'].rolling(window=50, min_periods=1).mean()
        
        # Validate we have enough data
        if len(df) < CONFIG['min_data_days']:
            logger.log(f"{stock_name}: Insufficient data ({len(df)} days, need {CONFIG['min_data_days']}+)", "WARNING")
            return None
        
        logger.log(f"{stock_name}: Loaded {len(df)} days of data")
        return df
        
    except Exception as e:
        logger.log(f"{stock_name}: Error loading data - {str(e)}", "ERROR")
        return None

# ============================================================================
# SAFE UTILITY FUNCTIONS
# ============================================================================

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safely divide two numbers, returning default if denominator is zero"""
    if denominator == 0 or pd.isna(denominator) or pd.isna(numerator):
        return default
    return numerator / denominator

def safe_percentage_change(current: float, previous: float, default: float = 0.0) -> float:
    """Calculate percentage change safely"""
    if previous == 0 or pd.isna(previous) or pd.isna(current):
        return default
    return ((current - previous) / previous) * 100

def get_default_volatility_dict() -> Dict:
    """Return default volatility analysis dictionary"""
    return {
        'daily_volatility_pct': 0.0,
        'annual_volatility_pct': 0.0,
        'high_low_volatility_pct': 0.0,
        'max_daily_gain': 0.0,
        'max_daily_loss': 0.0,
        'volatility_rating': 'N/A'
    }

def get_default_risk_dict() -> Dict:
    """Return default risk analysis dictionary"""
    return {
        'var_95_pct': 0.0,
        'expected_shortfall_pct': 0.0,
        'sharpe_ratio': 0.0,
        'risk_level': 'N/A'
    }

def get_default_probability_dict(current_price: float) -> Dict:
    """Return default probability analysis dictionary"""
    return {
        'prob_5x_pct': 0.0,
        'avg_projected_price': current_price,
        'median_projected_price': current_price,
        'best_case_price': current_price,
        'worst_case_price': current_price,
        'expected_return_pct': 0.0,
        'simulation_details': 'Insufficient data for simulation'
    }

def get_default_growth_dict() -> Dict:
    """Return default growth analysis dictionary"""
    return {
        'big_up_days': 0,
        'big_down_days': 0,
        'up_down_ratio': 0.0,
        'max_drawdown_pct': 0.0,
        'avg_recovery_days': 0.0,
        'growth_potential': 'N/A'
    }

def get_default_momentum_dict() -> Dict:
    """Return default momentum analysis dictionary"""
    return {
        'ma_20': None,
        'ma_50': None,
        'ma_status': 'N/A',
        'rsi': 50.0,
        'momentum_1m_pct': 0.0,
        'momentum_3m_pct': 0.0,
        'trend': 'N/A'
    }

# ============================================================================
# COMPREHENSIVE 5X SCORING ENGINE
# ============================================================================

class FiveXScorer:
    """Enhanced scoring engine for 5x potential with detailed metrics"""
    
    def __init__(self):
        self.analysis_results = {}
    
    def score_stock(self, stock_name: str, df: pd.DataFrame) -> Optional[Dict]:
        """
        Comprehensive scoring with detailed metrics.
        
        Args:
            stock_name: Name of the stock
            df: DataFrame with stock price data
            
        Returns:
            Dictionary with all analysis results or None if analysis fails
        """
        
        if df is None or len(df) < CONFIG['min_data_days']:
            return None
        
        current_price = df['Close'].iloc[-1]
        
        # Basic filters
        if current_price > CONFIG['max_price']:
            logger.log(f"{stock_name}: Price (₦{current_price:.2f}) exceeds max (₦{CONFIG['max_price']})", "WARNING")
            return None
        
        if current_price < CONFIG['min_price']:
            logger.log(f"{stock_name}: Price (₦{current_price:.2f}) below min (₦{CONFIG['min_price']})", "WARNING")
            return None
        
        print(f"\nAnalyzing {stock_name}...")
        print(f"   Current Price: N{current_price:.2f}")
        print(f"   5x Target: N{current_price * CONFIG['target_multiplier']:.2f}")
        
        results = {
            'stock': stock_name,
            'current_price': current_price,
            'target_price': current_price * CONFIG['target_multiplier'],
            'data_days': len(df),
            'start_date': df['Date'].iloc[0].strftime('%Y-%m-%d'),
            'end_date': df['Date'].iloc[-1].strftime('%Y-%m-%d'),
            'analysis_date': datetime.now().strftime('%Y-%m-%d'),
            'analysis_timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        try:
            # 1. PRICE ANALYSIS
            price_analysis = self._analyze_price(df)
            results.update(price_analysis)
            
            # 2. VOLATILITY ANALYSIS
            vol_analysis = self._analyze_volatility(df)
            results.update(vol_analysis)
            
            # 3. MOMENTUM ANALYSIS
            momentum_analysis = self._analyze_momentum(df)
            results.update(momentum_analysis)
            
            # 4. GROWTH POTENTIAL
            growth_analysis = self._analyze_growth_potential(df, current_price)
            results.update(growth_analysis)
            
            # 5. RISK ASSESSMENT
            risk_analysis = self._analyze_risk(df)
            results.update(risk_analysis)
            
            # 6. 5x PROBABILITY (Monte Carlo)
            prob_analysis = self._calculate_5x_probability(df, current_price)
            results.update(prob_analysis)
            
            # CALCULATE COMPOSITE SCORE
            results = self._calculate_composite_score(results)
            
            # GENERATE RECOMMENDATION
            results['recommendation'] = self._generate_recommendation(results)
            
            logger.log(f"{stock_name}: Analysis complete - Score: {results['composite_score']:.1f}/100")
            
            return results
            
        except Exception as e:
            logger.log(f"{stock_name}: Analysis failed - {str(e)}", "ERROR")
            return None
    
    def _analyze_price(self, df: pd.DataFrame) -> Dict:
        """Analyze price structure and levels"""
        
        current = df['Close'].iloc[-1]
        high_52w = df['Close'].max()
        low_52w = df['Close'].min()
        
        return {
            'price_52w_high': high_52w,
            'price_52w_low': low_52w,
            'price_from_52w_low': safe_percentage_change(current, low_52w),
            'price_to_52w_high': safe_percentage_change(high_52w, current),
            'avg_price': df['Close'].mean(),
            'median_price': df['Close'].median(),
            'price_std': df['Close'].std(),
            'price_range_pct': safe_divide((high_52w - low_52w), low_52w) * 100
        }
    
    def _analyze_volatility(self, df: pd.DataFrame) -> Dict:
        """Comprehensive volatility analysis"""
        
        returns = df['Returns'].dropna()
        
        if len(returns) < 20:
            return get_default_volatility_dict()
        
        try:
            daily_vol = returns.std()
            annual_vol = daily_vol * np.sqrt(CONFIG['trading_days_per_year']) * 100
            
            # Calculate high-low volatility if data available
            if 'High' in df.columns and 'Low' in df.columns:
                valid_rows = df[(df['High'] > 0) & (df['Low'] > 0) & (df['Close'] > 0)]
                if len(valid_rows) > 0:
                    high_low_vol = ((valid_rows['High'] - valid_rows['Low']) / valid_rows['Close']).mean() * 100
                else:
                    high_low_vol = daily_vol * 100 * 2
            else:
                high_low_vol = daily_vol * 100 * 2  # Approximate
            
            # Max gain and loss
            max_gain = returns.max() * 100 if len(returns) > 0 else 0
            max_loss = returns.min() * 100 if len(returns) > 0 else 0
            
            # Volatility rating
            if annual_vol > 80:
                vol_rating = 'HIGH'
            elif annual_vol > 40:
                vol_rating = 'MODERATE'
            else:
                vol_rating = 'LOW'
            
            return {
                'daily_volatility_pct': daily_vol * 100,
                'annual_volatility_pct': annual_vol,
                'high_low_volatility_pct': high_low_vol,
                'max_daily_gain': max_gain,
                'max_daily_loss': max_loss,
                'volatility_rating': vol_rating
            }
            
        except Exception as e:
            logger.log(f"Volatility analysis error: {e}", "WARNING")
            return get_default_volatility_dict()
    
    def _analyze_momentum(self, df: pd.DataFrame) -> Dict:
        """Momentum and trend analysis"""
        
        if len(df) < 20:
            return get_default_momentum_dict()
        
        try:
            current = df['Close'].iloc[-1]
            
            # Moving average analysis
            ma_20 = df['MA_20'].iloc[-1] if 'MA_20' in df.columns and not pd.isna(df['MA_20'].iloc[-1]) else None
            ma_50 = df['MA_50'].iloc[-1] if 'MA_50' in df.columns and not pd.isna(df['MA_50'].iloc[-1]) else None
            
            # MA status determination
            ma_status = "N/A"
            if ma_20 is not None and ma_50 is not None and ma_20 > 0 and ma_50 > 0:
                if current > ma_20 > ma_50:
                    ma_status = "STRONG BULLISH"
                elif current > ma_20:
                    ma_status = "MILD BULLISH"
                elif current < ma_20 < ma_50:
                    ma_status = "STRONG BEARISH"
                elif current < ma_20:
                    ma_status = "MILD BEARISH"
                else:
                    ma_status = "NEUTRAL"
            
            # RSI calculation (simplified)
            returns = df['Returns'].dropna()
            if len(returns) > 0:
                gains = returns[returns > 0]
                losses = returns[returns < 0].abs()
                
                avg_gain = gains.mean() if len(gains) > 0 else 0
                avg_loss = losses.mean() if len(losses) > 0 else 0
                
                if avg_loss == 0:
                    rsi = 100.0 if avg_gain > 0 else 50.0
                else:
                    rs = safe_divide(avg_gain, avg_loss, 1.0)
                    rsi = 100 - (100 / (1 + rs))
            else:
                rsi = 50.0
            
            # Recent momentum calculations (with safe division)
            momentum_1m = 0.0
            momentum_3m = 0.0
            
            if len(df) >= 20:
                price_20d_ago = df['Close'].iloc[-20]
                momentum_1m = safe_percentage_change(current, price_20d_ago)
            
            if len(df) >= 60:
                price_60d_ago = df['Close'].iloc[-60]
                momentum_3m = safe_percentage_change(current, price_60d_ago)
            
            # Trend direction
            trend = 'UP' if momentum_1m > 0 else 'DOWN' if momentum_1m < 0 else 'FLAT'
            
            return {
                'ma_20': ma_20,
                'ma_50': ma_50,
                'ma_status': ma_status,
                'rsi': rsi,
                'momentum_1m_pct': momentum_1m,
                'momentum_3m_pct': momentum_3m,
                'trend': trend
            }
            
        except Exception as e:
            logger.log(f"Momentum analysis error: {e}", "WARNING")
            return get_default_momentum_dict()
    
    def _analyze_growth_potential(self, df: pd.DataFrame, current_price: float) -> Dict:
        """Analyze growth characteristics for 5x potential"""
        
        if 'Returns' not in df.columns or df['Returns'].isna().all():
            return get_default_growth_dict()
        
        try:
            returns = df['Returns'].dropna()
            
            if len(returns) < 20:
                return get_default_growth_dict()
            
            # Count of big moves
            big_up_days = len(returns[returns > 0.05])
            big_down_days = len(returns[returns < -0.05])
            
            # Up/Down ratio (with safe division)
            up_down_ratio = safe_divide(big_up_days, big_down_days, 1.0)
            
            # Drawdown analysis
            prices = df['Close'].values
            peak = prices[0]
            max_drawdown = 0.0
            
            for price in prices:
                if price > peak:
                    peak = price
                if peak > 0:  # Safe division
                    drawdown = (price - peak) / peak * 100
                    if drawdown < max_drawdown:
                        max_drawdown = drawdown
            
            # Recovery analysis
            avg_recovery_days = self._calculate_recovery_days(df)
            
            # Growth potential rating
            if up_down_ratio > 1.5 and big_up_days > 10:
                growth_potential = 'HIGH'
            elif up_down_ratio > 1.0:
                growth_potential = 'MODERATE'
            else:
                growth_potential = 'LOW'
            
            return {
                'big_up_days': big_up_days,
                'big_down_days': big_down_days,
                'up_down_ratio': up_down_ratio,
                'max_drawdown_pct': max_drawdown,
                'avg_recovery_days': avg_recovery_days,
                'growth_potential': growth_potential
            }
            
        except Exception as e:
            logger.log(f"Growth analysis error: {e}", "WARNING")
            return get_default_growth_dict()
    
    def _calculate_recovery_days(self, df: pd.DataFrame) -> float:
        """Calculate average recovery days from drawdowns"""
        
        if len(df) < 20:
            return 0.0
        
        try:
            recoveries = []
            in_drawdown = False
            drawdown_start = 0
            entry_price = 0
            
            for i in range(1, len(df)):
                current = df['Close'].iloc[i]
                lookback_start = max(0, i - 20)
                prev_high = df['Close'].iloc[lookback_start:i].max()
                
                if prev_high <= 0:  # Safety check
                    continue
                
                drawdown = (current - prev_high) / prev_high * 100
                
                if drawdown < -10 and not in_drawdown:
                    in_drawdown = True
                    drawdown_start = i
                    entry_price = df['Close'].iloc[drawdown_start]
                elif in_drawdown and entry_price > 0 and current >= entry_price:
                    recoveries.append(i - drawdown_start)
                    in_drawdown = False
            
            return np.mean(recoveries) if recoveries else 0.0
            
        except Exception:
            return 0.0
    
    def _analyze_risk(self, df: pd.DataFrame) -> Dict:
        """Risk assessment metrics"""
        
        returns = df['Returns'].dropna()
        
        if len(returns) < 30:
            return get_default_risk_dict()
        
        try:
            # Value at Risk (95% confidence)
            var_95 = np.percentile(returns, 5) * 100
            
            # Expected shortfall (CVaR)
            var_threshold = np.percentile(returns, 5)
            tail_returns = returns[returns <= var_threshold]
            es_95 = tail_returns.mean() * 100 if len(tail_returns) > 0 else var_95
            
            # Sharpe ratio (assuming 0% risk-free rate for simplicity)
            if returns.std() > 0:
                sharpe = (returns.mean() / returns.std()) * np.sqrt(CONFIG['trading_days_per_year'])
            else:
                sharpe = 0.0
            
            # Risk level classification
            if abs(var_95) > 5:
                risk_level = 'HIGH'
            elif abs(var_95) > 3:
                risk_level = 'MODERATE'
            else:
                risk_level = 'LOW'
            
            return {
                'var_95_pct': var_95,
                'expected_shortfall_pct': es_95,
                'sharpe_ratio': sharpe,
                'risk_level': risk_level
            }
            
        except Exception as e:
            logger.log(f"Risk analysis error: {e}", "WARNING")
            return get_default_risk_dict()
    
    def _calculate_5x_probability(self, df: pd.DataFrame, current_price: float) -> Dict:
        """Calculate probability of reaching 5x target using Monte Carlo simulation"""
        
        returns = df['Returns'].dropna()
        
        if len(returns) < CONFIG['min_data_days']:
            return get_default_probability_dict(current_price)
        
        try:
            days = CONFIG['trading_days_per_year']  # 12 months
            simulations = CONFIG['simulations']
            target_price = current_price * CONFIG['target_multiplier']
            
            # Calculate return statistics for simulation
            mean_return = returns.mean()
            std_return = returns.std()
            
            # Enhanced Monte Carlo with momentum factor
            simulated_final_prices = []
            
            for _ in range(simulations):
                price = current_price
                momentum = 0
                
                for day in range(days):
                    # Sample from historical returns with small momentum adjustment
                    random_return = np.random.choice(returns)
                    
                    # Add slight momentum effect (mean reversion dampened)
                    momentum = momentum * 0.95 + random_return * 0.05
                    adjusted_return = random_return + momentum * 0.1
                    
                    # Apply return
                    price = price * (1 + adjusted_return)
                    
                    # Ensure price doesn't go negative
                    if price <= 0:
                        price = 0.01
                        break
                
                simulated_final_prices.append(price)
            
            final_prices = np.array(simulated_final_prices)
            
            # Calculate probabilities and statistics
            prob_5x = (final_prices >= target_price).sum() / simulations * 100
            
            return {
                'prob_5x_pct': prob_5x,
                'avg_projected_price': np.mean(final_prices),
                'median_projected_price': np.median(final_prices),
                'best_case_price': np.percentile(final_prices, 95),
                'worst_case_price': np.percentile(final_prices, 5),
                'expected_return_pct': (np.mean(final_prices) / current_price - 1) * 100,
                'simulation_details': f'{simulations} simulations over {days} days'
            }
            
        except Exception as e:
            logger.log(f"Probability calculation error: {e}", "WARNING")
            return get_default_probability_dict(current_price)
    
    def _calculate_composite_score(self, results: Dict) -> Dict:
        """Calculate composite 5x score (0-100)"""
        
        score = 0.0
        score_breakdown = {}
        
        # 1. Probability Score (0-30 points)
        # 10% probability = 30 points
        prob = results.get('prob_5x_pct', 0)
        prob_score = min(prob * 3, 30)
        score += prob_score
        score_breakdown['probability_score'] = prob_score
        
        # 2. Growth Potential (0-25 points)
        growth = results.get('growth_potential', 'N/A')
        if growth == 'HIGH':
            growth_score = 25
        elif growth == 'MODERATE':
            growth_score = 15
        else:
            growth_score = 5
        score += growth_score
        score_breakdown['growth_score'] = growth_score
        
        # 3. Volatility (0-20 points) - Need some volatility for 5x
        vol = results.get('annual_volatility_pct', 0)
        if 60 <= vol <= 120:  # Sweet spot for 5x potential
            vol_score = 20
        elif 40 <= vol < 60 or 120 < vol <= 150:
            vol_score = 15
        elif 20 <= vol < 40:
            vol_score = 10
        elif vol > 150:  # Too volatile, risky
            vol_score = 5
        else:
            vol_score = 5
        score += vol_score
        score_breakdown['volatility_score'] = vol_score
        
        # 4. Momentum (0-15 points)
        ma_status = results.get('ma_status', 'N/A')
        if ma_status == 'STRONG BULLISH':
            mom_score = 15
        elif ma_status == 'MILD BULLISH':
            mom_score = 10
        elif results.get('trend') == 'UP':
            mom_score = 7
        elif ma_status == 'NEUTRAL':
            mom_score = 5
        else:
            mom_score = 2
        score += mom_score
        score_breakdown['momentum_score'] = mom_score
        
        # 5. Risk-Adjusted Return (0-10 points)
        sharpe = results.get('sharpe_ratio', 0)
        if sharpe > 1.5:
            risk_score = 10
        elif sharpe > 1.0:
            risk_score = 8
        elif sharpe > 0.5:
            risk_score = 6
        elif sharpe > 0:
            risk_score = 4
        else:
            risk_score = 2
        score += risk_score
        score_breakdown['risk_adjusted_score'] = risk_score
        
        results['composite_score'] = min(score, 100)
        results['score_breakdown'] = score_breakdown
        
        # Calculate rating
        if score >= 70:
            results['rating'] = 'STRONG BUY'
        elif score >= 55:
            results['rating'] = 'BUY'
        elif score >= 40:
            results['rating'] = 'HOLD'
        elif score >= 25:
            results['rating'] = 'SELL'
        else:
            results['rating'] = 'STRONG SELL'
        
        return results
    
    def _generate_recommendation(self, results: Dict) -> str:
        """Generate detailed recommendation text"""
        
        stock = results['stock']
        score = results['composite_score']
        rating = results['rating']
        price = results['current_price']
        target = results['target_price']
        prob_5x = results['prob_5x_pct']
        
        rec = []
        rec.append(f"STOCK: {stock}")
        rec.append(f"RATING: {rating} (Score: {score:.1f}/100)")
        rec.append(f"CURRENT PRICE: N{price:.2f}")
        rec.append(f"5X TARGET: N{target:.2f}")
        rec.append(f"5X PROBABILITY: {prob_5x:.1f}%")
        
        # Monthly growth required for 5x in 12 months
        monthly_growth_required = (CONFIG['target_multiplier'] ** (1/12) - 1) * 100
        rec.append(f"MONTHLY GROWTH NEEDED: {monthly_growth_required:.1f}%")
        
        if prob_5x > 15:
            rec.append("\n*** STRONG 5X POTENTIAL DETECTED! ***")
            rec.append("Key Strengths:")
            rec.append(f"- High probability ({prob_5x:.1f}%) of reaching N{target:.2f}")
            rec.append(f"- Current price at N{price:.2f} offers good entry")
            
            if results.get('volatility_rating') == 'HIGH':
                rec.append("- High volatility provides opportunity for rapid gains")
            if results.get('growth_potential') == 'HIGH':
                rec.append("- Historical data shows strong growth characteristics")
            if results.get('ma_status') in ['STRONG BULLISH', 'MILD BULLISH']:
                rec.append("- Positive momentum with bullish trend")
        elif prob_5x > 5:
            rec.append("\n*** MODERATE 5X POTENTIAL ***")
            rec.append("This stock shows some characteristics for growth but with limitations.")
        else:
            rec.append("\n*** LIMITED 5X POTENTIAL ***")
            rec.append("This stock has low probability of reaching 5x target.")
        
        rec.append("\nKEY METRICS:")
        rec.append(f"- Annual Volatility: {results.get('annual_volatility_pct', 0):.1f}%")
        rec.append(f"- Max Drawdown: {results.get('max_drawdown_pct', 0):.1f}%")
        rec.append(f"- 1M Momentum: {results.get('momentum_1m_pct', 0):.1f}%")
        rec.append(f"- 3M Momentum: {results.get('momentum_3m_pct', 0):.1f}%")
        rec.append(f"- Up/Down Ratio: {results.get('up_down_ratio', 0):.2f}")
        rec.append(f"- RSI: {results.get('rsi', 50):.1f}")
        
        rec.append("\nRISK CONSIDERATIONS:")
        rec.append(f"- 95% Value at Risk: {results.get('var_95_pct', 0):.1f}% (daily)")
        rec.append(f"- Expected Shortfall: {results.get('expected_shortfall_pct', 0):.1f}%")
        rec.append(f"- Sharpe Ratio: {results.get('sharpe_ratio', 0):.2f}")
        rec.append(f"- Risk Level: {results.get('risk_level', 'N/A')}")
        
        rec.append("\nRECOMMENDED ACTION:")
        if rating in ['STRONG BUY', 'BUY']:
            entry_low = price * 0.85
            entry_high = price
            stop_loss = price * 0.70
            target_2x = price * 2
            
            rec.append("Consider building a position with proper risk management:")
            rec.append(f"- Entry Zone: N{entry_low:.2f} - N{entry_high:.2f}")
            rec.append(f"- Stop Loss: N{stop_loss:.2f} (-30% from entry)")
            rec.append(f"- Target 1 (2x): N{target_2x:.2f}")
            rec.append(f"- Target 2 (5x): N{target:.2f}")
            rec.append("- Position Size: Max 5-10% of portfolio per stock")
            rec.append("- Scale in: Consider buying in 2-3 tranches")
        elif rating == 'HOLD':
            rec.append("- Monitor for improved momentum before entry")
            rec.append("- Wait for price pullback to better entry point")
            rec.append("- Re-evaluate in 2-4 weeks")
        else:
            rec.append("- Avoid new positions")
            rec.append("- If holding, consider reducing or exiting")
            rec.append("- Look for better opportunities elsewhere")
        
        return "\n".join(rec)

# ============================================================================
# DETAILED TEXT REPORT GENERATOR (WINDOWS COMPATIBLE)
# ============================================================================

class ReportGenerator:
    """Generates detailed text reports for each stock"""
    
    @staticmethod
    def generate_stock_report(results: Dict) -> Optional[str]:
        """Create comprehensive text report for a single stock"""
        
        if not results:
            return None
        
        stock = results['stock']
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        # Create detailed report with UTF-8 encoding
        report_file = os.path.join(CONFIG['analysis_folder'], f"{stock}_analysis_{timestamp}.txt")
        
        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                # Header
                f.write("=" * 80 + "\n")
                f.write("5X PENNY STOCK ANALYSIS REPORT\n")
                f.write("=" * 80 + "\n\n")
                
                f.write(f"Stock: {results['stock']}\n")
                f.write(f"Analysis Date: {results['analysis_date']}\n")
                f.write(f"Data Period: {results['start_date']} to {results['end_date']}\n")
                f.write(f"Data Points: {results['data_days']} trading days\n\n")
                
                # Executive Summary
                f.write("=" * 80 + "\n")
                f.write("EXECUTIVE SUMMARY\n")
                f.write("=" * 80 + "\n\n")
                
                f.write(f"COMPOSITE SCORE: {results['composite_score']:.1f}/100\n")
                f.write(f"RATING: {results['rating']}\n")
                f.write(f"CURRENT PRICE: N{results['current_price']:.2f}\n")
                f.write(f"5X TARGET PRICE: N{results['target_price']:.2f}\n")
                f.write(f"5X PROBABILITY: {results['prob_5x_pct']:.1f}%\n\n")
                
                # Score Breakdown
                if 'score_breakdown' in results:
                    f.write("Score Breakdown:\n")
                    breakdown = results['score_breakdown']
                    f.write(f"  - Probability Score: {breakdown.get('probability_score', 0):.1f}/30\n")
                    f.write(f"  - Growth Score: {breakdown.get('growth_score', 0):.1f}/25\n")
                    f.write(f"  - Volatility Score: {breakdown.get('volatility_score', 0):.1f}/20\n")
                    f.write(f"  - Momentum Score: {breakdown.get('momentum_score', 0):.1f}/15\n")
                    f.write(f"  - Risk-Adjusted Score: {breakdown.get('risk_adjusted_score', 0):.1f}/10\n\n")
                
                # Price Analysis
                f.write("=" * 80 + "\n")
                f.write("PRICE ANALYSIS\n")
                f.write("=" * 80 + "\n\n")
                
                f.write(f"52-Week High: N{results.get('price_52w_high', 0):.2f}\n")
                f.write(f"52-Week Low: N{results.get('price_52w_low', 0):.2f}\n")
                f.write(f"From 52W Low: +{results.get('price_from_52w_low', 0):.1f}%\n")
                f.write(f"To 52W High: {results.get('price_to_52w_high', 0):.1f}%\n")
                f.write(f"Average Price: N{results.get('avg_price', 0):.2f}\n")
                f.write(f"Median Price: N{results.get('median_price', 0):.2f}\n")
                f.write(f"Price Range: {results.get('price_range_pct', 0):.1f}%\n\n")
                
                # Volatility Analysis
                f.write("=" * 80 + "\n")
                f.write("VOLATILITY ANALYSIS\n")
                f.write("=" * 80 + "\n\n")
                
                f.write(f"Daily Volatility: {results.get('daily_volatility_pct', 0):.2f}%\n")
                f.write(f"Annual Volatility: {results.get('annual_volatility_pct', 0):.1f}%\n")
                f.write(f"High-Low Volatility: {results.get('high_low_volatility_pct', 0):.2f}%\n")
                f.write(f"Volatility Rating: {results.get('volatility_rating', 'N/A')}\n")
                f.write(f"Max Daily Gain: +{results.get('max_daily_gain', 0):.1f}%\n")
                f.write(f"Max Daily Loss: {results.get('max_daily_loss', 0):.1f}%\n\n")
                
                # Momentum Analysis
                f.write("=" * 80 + "\n")
                f.write("MOMENTUM & TREND ANALYSIS\n")
                f.write("=" * 80 + "\n\n")
                
                ma_20 = results.get('ma_20')
                ma_50 = results.get('ma_50')
                ma_20_str = f"N{ma_20:.2f}" if ma_20 is not None else "N/A"
                ma_50_str = f"N{ma_50:.2f}" if ma_50 is not None else "N/A"
                
                f.write(f"MA(20): {ma_20_str}\n")
                f.write(f"MA(50): {ma_50_str}\n")
                f.write(f"MA Status: {results.get('ma_status', 'N/A')}\n")
                f.write(f"RSI (14-day equivalent): {results.get('rsi', 50):.1f}\n")
                f.write(f"1-Month Momentum: {results.get('momentum_1m_pct', 0):.1f}%\n")
                f.write(f"3-Month Momentum: {results.get('momentum_3m_pct', 0):.1f}%\n")
                f.write(f"Trend Direction: {results.get('trend', 'N/A')}\n\n")
                
                # Growth Potential
                f.write("=" * 80 + "\n")
                f.write("GROWTH POTENTIAL ANALYSIS\n")
                f.write("=" * 80 + "\n\n")
                
                f.write(f"Big Up Days (>5%): {results.get('big_up_days', 0)}\n")
                f.write(f"Big Down Days (>5%): {results.get('big_down_days', 0)}\n")
                f.write(f"Up/Down Ratio: {results.get('up_down_ratio', 0):.2f}\n")
                f.write(f"Max Drawdown: {results.get('max_drawdown_pct', 0):.1f}%\n")
                f.write(f"Avg Recovery Days: {results.get('avg_recovery_days', 0):.1f}\n")
                f.write(f"Growth Potential Rating: {results.get('growth_potential', 'N/A')}\n\n")
                
                # Risk Assessment
                f.write("=" * 80 + "\n")
                f.write("RISK ASSESSMENT\n")
                f.write("=" * 80 + "\n\n")
                
                f.write(f"95% Value at Risk (VaR): {results.get('var_95_pct', 0):.1f}% daily\n")
                f.write(f"Expected Shortfall (CVaR): {results.get('expected_shortfall_pct', 0):.1f}%\n")
                f.write(f"Sharpe Ratio: {results.get('sharpe_ratio', 0):.2f}\n")
                f.write(f"Risk Level: {results.get('risk_level', 'N/A')}\n\n")
                
                # 5X Projection
                f.write("=" * 80 + "\n")
                f.write("5X PROJECTION ANALYSIS (Monte Carlo Simulation)\n")
                f.write("=" * 80 + "\n\n")
                
                f.write(f"Simulation Details: {results.get('simulation_details', 'N/A')}\n")
                f.write(f"Probability of 5x: {results.get('prob_5x_pct', 0):.1f}%\n")
                f.write(f"Average Projected Price: N{results.get('avg_projected_price', 0):.2f}\n")
                f.write(f"Median Projected Price: N{results.get('median_projected_price', 0):.2f}\n")
                f.write(f"Best Case (95th percentile): N{results.get('best_case_price', 0):.2f}\n")
                f.write(f"Worst Case (5th percentile): N{results.get('worst_case_price', 0):.2f}\n")
                f.write(f"Expected Return: {results.get('expected_return_pct', 0):.1f}%\n\n")
                
                # Investment Recommendation
                f.write("=" * 80 + "\n")
                f.write("INVESTMENT RECOMMENDATION\n")
                f.write("=" * 80 + "\n\n")
                
                f.write(results.get('recommendation', 'No recommendation available'))
                
                # Disclaimer
                f.write("\n\n" + "=" * 80 + "\n")
                f.write("DISCLAIMER\n")
                f.write("=" * 80 + "\n\n")
                f.write("This analysis is for informational and educational purposes only.\n")
                f.write("5x targets are extremely ambitious and carry very high risk.\n")
                f.write("Penny stocks are volatile and may lose substantial or all value.\n")
                f.write("Past performance does not guarantee future results.\n")
                f.write("This is NOT financial advice - always do your own research.\n")
                f.write("Only invest money you can afford to lose completely.\n")
                f.write("Consider consulting a qualified financial advisor.\n")
            
            print(f"   [OK] Report saved: {report_file}")
            
            # Create summary file
            summary_file = os.path.join(CONFIG['results_folder'], f"{stock}_summary.txt")
            ReportGenerator._create_summary_file(results, summary_file)
            
            return report_file
            
        except Exception as e:
            logger.log(f"Could not save report for {stock}: {e}", "ERROR")
            return None
    
    @staticmethod
    def _create_summary_file(results: Dict, filepath: str):
        """Create a one-page summary file"""
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"{'='*50}\n")
                f.write(f"{results['stock']} - SUMMARY\n")
                f.write(f"{'='*50}\n\n")
                f.write(f"Date: {results['analysis_date']}\n")
                f.write(f"Rating: {results['rating']} ({results['composite_score']:.1f}/100)\n")
                f.write(f"Current: N{results['current_price']:.2f}\n")
                f.write(f"Target 5x: N{results['target_price']:.2f}\n")
                f.write(f"5x Probability: {results['prob_5x_pct']:.1f}%\n")
                f.write(f"Volatility: {results['annual_volatility_pct']:.1f}%\n")
                f.write(f"Trend: {results.get('trend', 'N/A')}\n")
                f.write(f"Risk Level: {results.get('risk_level', 'N/A')}\n\n")
                
                # Extract action recommendation safely
                rec_text = results.get('recommendation', '')
                action = "See full report"
                try:
                    if 'RECOMMENDED ACTION:' in rec_text:
                        parts = rec_text.split('RECOMMENDED ACTION:')
                        if len(parts) > 1:
                            action_lines = parts[1].strip().split('\n')
                            if action_lines:
                                action = action_lines[0].strip()
                except Exception:
                    pass
                
                f.write(f"Action: {action}\n")
        except Exception as e:
            logger.log(f"Could not create summary file: {e}", "WARNING")

# ============================================================================
# COMPREHENSIVE CHART GENERATOR
# ============================================================================

class ChartGenerator:
    """Generates comprehensive charts for each stock"""
    
    @staticmethod
    def generate_stock_charts(stock_name: str, df: pd.DataFrame, results: Dict) -> Optional[str]:
        """
        Create multiple charts for a stock.
        
        Args:
            stock_name: Name of the stock
            df: DataFrame with stock data
            results: Analysis results dictionary
            
        Returns:
            Path to saved chart or None
        """
        
        if df is None or len(df) < 30:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        try:
            # Create a figure with multiple subplots
            fig = plt.figure(figsize=(16, 12))
            fig.patch.set_facecolor('white')
            
            # 1. Price Chart with Moving Averages
            ax1 = plt.subplot(3, 2, 1)
            ax1.plot(df['Date'], df['Close'], label='Price', linewidth=2, color='#2E86AB')
            if 'MA_20' in df.columns:
                ax1.plot(df['Date'], df['MA_20'], label='MA(20)', linewidth=1.5, 
                        color='#F6AE2D', alpha=0.8)
            if 'MA_50' in df.columns:
                ax1.plot(df['Date'], df['MA_50'], label='MA(50)', linewidth=1.5, 
                        color='#E94F37', alpha=0.8)
            ax1.set_title(f'{stock_name} - Price Chart', fontweight='bold', fontsize=11)
            ax1.set_ylabel('Price (N)')
            ax1.legend(loc='upper left', fontsize=8)
            ax1.grid(True, alpha=0.3)
            ax1.tick_params(axis='x', rotation=45)
            
            # 2. Daily Returns Distribution
            ax2 = plt.subplot(3, 2, 2)
            returns = df['Returns'].dropna() * 100
            if len(returns) > 0:
                ax2.hist(returns, bins=50, alpha=0.7, color='#28A745', edgecolor='black', linewidth=0.5)
                ax2.axvline(returns.mean(), color='#DC3545', linestyle='--', linewidth=2, 
                           label=f'Mean: {returns.mean():.2f}%')
                ax2.axvline(0, color='black', linestyle='-', alpha=0.5, linewidth=1)
            ax2.set_title('Daily Returns Distribution', fontweight='bold', fontsize=11)
            ax2.set_xlabel('Daily Return (%)')
            ax2.set_ylabel('Frequency')
            ax2.legend(fontsize=8)
            ax2.grid(True, alpha=0.3)
            
            # 3. Cumulative Returns
            ax3 = plt.subplot(3, 2, 3)
            returns_clean = df['Returns'].dropna()
            if len(returns_clean) > 0:
                cumulative_returns = (1 + returns_clean).cumprod() - 1
                ax3.fill_between(df['Date'].iloc[1:len(cumulative_returns)+1], 
                                cumulative_returns * 100, 0, 
                                where=(cumulative_returns >= 0), 
                                color='#28A745', alpha=0.3)
                ax3.fill_between(df['Date'].iloc[1:len(cumulative_returns)+1], 
                                cumulative_returns * 100, 0, 
                                where=(cumulative_returns < 0), 
                                color='#DC3545', alpha=0.3)
                ax3.plot(df['Date'].iloc[1:len(cumulative_returns)+1], 
                        cumulative_returns * 100, color='#6C757D', linewidth=1.5)
            ax3.axhline(0, color='black', linestyle='-', alpha=0.3)
            ax3.set_title('Cumulative Returns', fontweight='bold', fontsize=11)
            ax3.set_ylabel('Cumulative Return (%)')
            ax3.grid(True, alpha=0.3)
            ax3.tick_params(axis='x', rotation=45)
            
            # 4. Volume or Price Ranges
            ax4 = plt.subplot(3, 2, 4)
            if 'Volume' in df.columns and df['Volume'].notna().sum() > 0:
                volume_data = df[['Date', 'Volume']].dropna()
                if len(volume_data) > 0:
                    colors = ['#28A745' if df['Returns'].iloc[i] >= 0 else '#DC3545' 
                             for i in range(len(df)) if i < len(volume_data)]
                    if len(colors) < len(volume_data):
                        colors.extend(['#6C757D'] * (len(volume_data) - len(colors)))
                    ax4.bar(volume_data['Date'], volume_data['Volume'], 
                           alpha=0.6, color=colors[:len(volume_data)], width=1)
                    ax4.set_title('Trading Volume', fontweight='bold', fontsize=11)
                    ax4.set_ylabel('Volume')
            elif 'High' in df.columns and 'Low' in df.columns:
                valid_rows = df[(df['High'] > 0) & (df['Low'] > 0) & (df['Close'] > 0)]
                if len(valid_rows) > 0:
                    ranges = (valid_rows['High'] - valid_rows['Low']) / valid_rows['Close'] * 100
                    ax4.plot(valid_rows['Date'], ranges, color='#E94F37', alpha=0.7, linewidth=1)
                    ax4.axhline(ranges.mean(), color='#2E86AB', linestyle='--', 
                               label=f'Avg: {ranges.mean():.2f}%')
                    ax4.set_title('Daily Price Range (% of Close)', fontweight='bold', fontsize=11)
                    ax4.set_ylabel('Range (%)')
                    ax4.legend(fontsize=8)
            ax4.grid(True, alpha=0.3)
            ax4.tick_params(axis='x', rotation=45)
            
            # 5. Drawdown Chart
            ax5 = plt.subplot(3, 2, 5)
            prices = df['Close'].values
            peak = np.maximum.accumulate(prices)
            # Avoid division by zero
            drawdown = np.where(peak > 0, (prices - peak) / peak * 100, 0)
            ax5.fill_between(df['Date'], drawdown, 0, color='#DC3545', alpha=0.4)
            ax5.plot(df['Date'], drawdown, color='#DC3545', linewidth=1)
            ax5.set_title('Drawdown Analysis', fontweight='bold', fontsize=11)
            ax5.set_ylabel('Drawdown (%)')
            ax5.set_xlabel('Date')
            ax5.grid(True, alpha=0.3)
            ax5.tick_params(axis='x', rotation=45)
            
            # 6. 5x Target Visualization
            ax6 = plt.subplot(3, 2, 6)
            
            # Create bar chart for current vs target
            labels = ['Current\nPrice', '2x\nTarget', '5x\nTarget']
            values = [results['current_price'], 
                     results['current_price'] * 2, 
                     results['target_price']]
            colors = ['#2E86AB', '#F6AE2D', '#28A745']
            
            bars = ax6.bar(labels, values, color=colors, alpha=0.8, edgecolor='black', linewidth=1)
            ax6.set_title(f"Price Targets | 5x Prob: {results.get('prob_5x_pct', 0):.1f}%", 
                         fontweight='bold', fontsize=11)
            ax6.set_ylabel('Price (N)')
            
            # Add value labels on bars
            for bar, value in zip(bars, values):
                height = bar.get_height()
                ax6.text(bar.get_x() + bar.get_width()/2., height,
                        f'N{value:.2f}', ha='center', va='bottom', 
                        fontweight='bold', fontsize=9)
            
            # Add rating box
            rating = results.get('rating', 'N/A')
            rating_color = {'STRONG BUY': '#28A745', 'BUY': '#90EE90', 
                           'HOLD': '#FFD700', 'SELL': '#FFB6C1', 
                           'STRONG SELL': '#DC3545'}.get(rating, '#808080')
            
            ax6.text(0.5, 0.85, f"Rating: {rating}", transform=ax6.transAxes, 
                    ha='center', fontsize=12, fontweight='bold',
                    bbox=dict(boxstyle='round,pad=0.5', facecolor=rating_color, alpha=0.7))
            
            ax6.text(0.5, 0.72, f"Score: {results['composite_score']:.1f}/100", 
                    transform=ax6.transAxes, ha='center', fontsize=10,
                    bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.8))
            
            # Overall title
            plt.suptitle(f'{stock_name} - 5X Analysis Dashboard', 
                        fontsize=14, fontweight='bold', y=0.98)
            plt.tight_layout(rect=[0, 0, 1, 0.96])
            
            # Save the dashboard chart
            chart_file = os.path.join(CONFIG['charts_folder'], f'{stock_name}_dashboard_{timestamp}.png')
            plt.savefig(chart_file, dpi=150, bbox_inches='tight', facecolor='white')
            plt.close(fig)
            
            print(f"   [CHART] Dashboard saved: {chart_file}")
            
            # Create simple price chart for quick reference
            ChartGenerator._create_simple_chart(stock_name, df, results, timestamp)
            
            return chart_file
            
        except Exception as e:
            logger.log(f"Could not create charts for {stock_name}: {e}", "WARNING")
            plt.close('all')  # Clean up any open figures
            return None
    
    @staticmethod
    def _create_simple_chart(stock_name: str, df: pd.DataFrame, results: Dict, timestamp: str):
        """Create a simple price chart for quick reference"""
        try:
            fig, ax = plt.subplots(figsize=(10, 6))
            fig.patch.set_facecolor('white')
            
            ax.plot(df['Date'], df['Close'], linewidth=2, color='#2E86AB')
            
            # Add current price line
            ax.axhline(results['current_price'], color='#28A745', linestyle='--', 
                      alpha=0.7, label=f"Current: N{results['current_price']:.2f}")
            
            ax.set_title(f"{stock_name} | {results['rating']} | Score: {results['composite_score']:.1f}", 
                        fontweight='bold')
            ax.set_xlabel('Date')
            ax.set_ylabel('Price (N)')
            ax.legend(loc='upper left')
            ax.grid(True, alpha=0.3)
            plt.xticks(rotation=45)
            plt.tight_layout()
            
            simple_chart = os.path.join(CONFIG['charts_folder'], f'{stock_name}_price_{timestamp}.png')
            plt.savefig(simple_chart, dpi=100, facecolor='white')
            plt.close(fig)
            
        except Exception:
            plt.close('all')

# ============================================================================
# SUMMARY REPORT GENERATOR (WINDOWS COMPATIBLE)
# ============================================================================

class SummaryGenerator:
    """Generates overall summary reports"""
    
    @staticmethod
    def generate_master_summary(all_results: List[Dict]) -> Optional[str]:
        """Create master summary of all analyzed stocks"""
        
        if not all_results:
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        summary_file = os.path.join(CONFIG['results_folder'], f'master_summary_{timestamp}.txt')
        
        # Sort by composite score
        sorted_results = sorted(all_results, key=lambda x: x.get('composite_score', 0), reverse=True)
        
        try:
            with open(summary_file, 'w', encoding='utf-8') as f:
                # Header
                f.write("=" * 100 + "\n")
                f.write("5X PENNY STOCK HUNTER - MASTER SUMMARY REPORT\n")
                f.write("=" * 100 + "\n\n")
                
                f.write(f"Report Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Total Stocks Analyzed: {len(all_results)}\n")
                f.write(f"Analysis Target: {CONFIG['target_multiplier']}x in {CONFIG['target_months']} months\n")
                f.write(f"Price Range: N{CONFIG['min_price']} - N{CONFIG['max_price']}\n")
                f.write(f"Minimum Data: {CONFIG['min_data_days']} trading days\n\n")
                
                # Top stocks table
                f.write("=" * 100 + "\n")
                f.write("RANKED STOCKS BY 5X POTENTIAL\n")
                f.write("=" * 100 + "\n\n")
                
                # Table header
                header = f"{'Rank':<6}{'Stock':<15}{'Price':<12}{'Score':<10}{'5x Prob':<12}{'Rating':<15}{'Vol%':<10}{'Risk':<10}\n"
                f.write(header)
                f.write("-" * 100 + "\n")
                
                for i, result in enumerate(sorted_results, 1):
                    stock = result['stock'][:14]
                    price = result.get('current_price', 0)
                    score = result.get('composite_score', 0)
                    prob = result.get('prob_5x_pct', 0)
                    rating = result.get('rating', 'N/A')
                    vol = result.get('annual_volatility_pct', 0)
                    risk = result.get('risk_level', 'N/A')
                    
                    row = f"{i:<6}{stock:<15}N{price:<11.2f}{score:<10.1f}{prob:<11.1f}%{rating:<15}{vol:<9.1f}%{risk:<10}\n"
                    f.write(row)
                
                # Statistical Summary
                f.write("\n" + "=" * 100 + "\n")
                f.write("STATISTICAL SUMMARY\n")
                f.write("=" * 100 + "\n\n")
                
                scores = [r.get('composite_score', 0) for r in all_results]
                probs = [r.get('prob_5x_pct', 0) for r in all_results]
                prices = [r.get('current_price', 0) for r in all_results]
                vols = [r.get('annual_volatility_pct', 0) for r in all_results]
                
                f.write(f"Score Statistics:\n")
                f.write(f"  - Average: {np.mean(scores):.1f}/100\n")
                f.write(f"  - Median: {np.median(scores):.1f}/100\n")
                f.write(f"  - Highest: {np.max(scores):.1f}/100\n")
                f.write(f"  - Lowest: {np.min(scores):.1f}/100\n")
                f.write(f"  - Std Dev: {np.std(scores):.1f}\n\n")
                
                f.write(f"5x Probability Statistics:\n")
                f.write(f"  - Average: {np.mean(probs):.1f}%\n")
                f.write(f"  - Stocks with >15% probability: {sum(1 for p in probs if p > 15)}\n")
                f.write(f"  - Stocks with >10% probability: {sum(1 for p in probs if p > 10)}\n")
                f.write(f"  - Stocks with >5% probability: {sum(1 for p in probs if p > 5)}\n\n")
                
                f.write(f"Price Statistics:\n")
                f.write(f"  - Average: N{np.mean(prices):.2f}\n")
                f.write(f"  - Median: N{np.median(prices):.2f}\n")
                f.write(f"  - Range: N{np.min(prices):.2f} - N{np.max(prices):.2f}\n\n")
                
                f.write(f"Volatility Statistics:\n")
                f.write(f"  - Average Annual: {np.mean(vols):.1f}%\n")
                f.write(f"  - High Volatility (>80%): {sum(1 for v in vols if v > 80)} stocks\n\n")
                
                # Rating Distribution
                ratings = [r.get('rating', 'N/A') for r in all_results]
                rating_counts = {}
                for rating in ratings:
                    rating_counts[rating] = rating_counts.get(rating, 0) + 1
                
                f.write("Rating Distribution:\n")
                rating_order = ['STRONG BUY', 'BUY', 'HOLD', 'SELL', 'STRONG SELL', 'N/A']
                for rating in rating_order:
                    if rating in rating_counts:
                        count = rating_counts[rating]
                        pct = count / len(all_results) * 100
                        f.write(f"  - {rating:<12}: {count} stocks ({pct:.1f}%)\n")
                
                # Top Picks
                f.write("\n" + "=" * 100 + "\n")
                f.write("TOP 5 PICKS FOR 5X POTENTIAL\n")
                f.write("=" * 100 + "\n")
                
                for i, result in enumerate(sorted_results[:5], 1):
                    f.write(f"\n{i}. {result['stock']}\n")
                    f.write(f"   Current Price: N{result['current_price']:.2f}\n")
                    f.write(f"   5x Target: N{result['target_price']:.2f}\n")
                    f.write(f"   Score: {result['composite_score']:.1f}/100 ({result['rating']})\n")
                    f.write(f"   5x Probability: {result['prob_5x_pct']:.1f}%\n")
                    f.write(f"   Volatility: {result.get('annual_volatility_pct', 0):.1f}%\n")
                    f.write(f"   Trend: {result.get('trend', 'N/A')} | MA Status: {result.get('ma_status', 'N/A')}\n")
                    
                    # Entry recommendation
                    price = result['current_price']
                    f.write(f"   Entry Zone: N{price*0.85:.2f} - N{price:.2f}\n")
                    f.write(f"   Stop Loss: N{price*0.70:.2f}\n")
                
                # Action Plan
                f.write("\n" + "=" * 100 + "\n")
                f.write("RECOMMENDED ACTION PLAN\n")
                f.write("=" * 100 + "\n\n")
                
                f.write("IMMEDIATE ACTIONS:\n")
                f.write("1. Review detailed reports in 'stock_analysis' folder\n")
                f.write("2. Study charts in '5x_charts' folder\n")
                f.write("3. Focus on stocks rated 'BUY' or 'STRONG BUY'\n")
                f.write("4. Verify current prices before trading\n\n")
                
                f.write("PORTFOLIO CONSTRUCTION:\n")
                f.write("1. Select 3-5 top-rated stocks for diversification\n")
                f.write("2. Allocate max 5-10% of portfolio per stock\n")
                f.write("3. Use entry zones to scale in positions\n")
                f.write("4. Always set stop-losses (suggested: 25-30% below entry)\n")
                f.write("5. Plan exit strategy before entering\n\n")
                
                f.write("ONGOING MANAGEMENT:\n")
                f.write("1. Monitor positions weekly\n")
                f.write("2. Re-run analysis monthly\n")
                f.write("3. Adjust stops as price moves up\n")
                f.write("4. Take partial profits at 2x target\n")
                f.write("5. Let winners run with trailing stops\n")
                
                # Disclaimer
                f.write("\n" + "=" * 100 + "\n")
                f.write("IMPORTANT DISCLAIMER\n")
                f.write("=" * 100 + "\n\n")
                
                f.write("WARNING - READ CAREFULLY:\n\n")
                f.write("1. This analysis is for EDUCATIONAL and INFORMATIONAL purposes only.\n")
                f.write("2. 5x targets are EXTREMELY AMBITIOUS and carry VERY HIGH RISK.\n")
                f.write("3. Penny stocks are inherently volatile and speculative.\n")
                f.write("4. You may lose ALL of your invested capital.\n")
                f.write("5. Past performance does NOT guarantee future results.\n")
                f.write("6. This is NOT financial advice or a recommendation to trade.\n")
                f.write("7. ALWAYS do your own research before investing.\n")
                f.write("8. Only invest money you can afford to lose COMPLETELY.\n")
                f.write("9. Consider consulting a qualified financial advisor.\n")
                f.write("10. The authors are not responsible for any trading losses.\n")
            
            print(f"[OK] Master summary saved: {summary_file}")
            
            # Create quick reference file
            SummaryGenerator._create_quick_reference(sorted_results)
            
            # Create CSV export
            SummaryGenerator._create_csv_export(sorted_results, timestamp)
            
            return summary_file
            
        except Exception as e:
            logger.log(f"Could not save master summary: {e}", "ERROR")
            return None
    
    @staticmethod
    def _create_quick_reference(sorted_results: List[Dict]):
        """Create quick reference file"""
        try:
            quick_file = os.path.join(CONFIG['results_folder'], 'quick_reference.txt')
            with open(quick_file, 'w', encoding='utf-8') as f:
                f.write("5X STOCK HUNTER - QUICK REFERENCE\n")
                f.write(f"Updated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
                f.write("=" * 50 + "\n\n")
                
                f.write("TOP 10 STOCKS BY SCORE:\n")
                f.write("-" * 50 + "\n")
                for i, result in enumerate(sorted_results[:10], 1):
                    f.write(f"{i:2}. {result['stock']:<12} N{result['current_price']:>8.2f}  ")
                    f.write(f"Score: {result['composite_score']:5.1f}  {result['rating']}\n")
                
                f.write("\n" + "-" * 50 + "\n")
                
                # Quick stats
                buy_count = sum(1 for r in sorted_results if r.get('rating') in ['STRONG BUY', 'BUY'])
                f.write(f"Stocks with BUY rating: {buy_count}\n")
                
                high_prob = [r for r in sorted_results if r.get('prob_5x_pct', 0) > 10]
                f.write(f"Stocks with >10% 5x probability: {len(high_prob)}\n")
                
            print(f"[OK] Quick reference saved")
            
        except Exception as e:
            logger.log(f"Could not create quick reference: {e}", "WARNING")
    
    @staticmethod
    def _create_csv_export(sorted_results: List[Dict], timestamp: str):
        """Export results to CSV for further analysis"""
        try:
            csv_file = os.path.join(CONFIG['results_folder'], f'analysis_results_{timestamp}.csv')
            
            # Flatten results for CSV
            csv_data = []
            for result in sorted_results:
                row = {
                    'Stock': result.get('stock', ''),
                    'Current_Price': result.get('current_price', 0),
                    'Target_5x': result.get('target_price', 0),
                    'Composite_Score': result.get('composite_score', 0),
                    'Rating': result.get('rating', ''),
                    'Prob_5x_Pct': result.get('prob_5x_pct', 0),
                    'Annual_Volatility': result.get('annual_volatility_pct', 0),
                    'Risk_Level': result.get('risk_level', ''),
                    'Trend': result.get('trend', ''),
                    'MA_Status': result.get('ma_status', ''),
                    'Momentum_1M': result.get('momentum_1m_pct', 0),
                    'Momentum_3M': result.get('momentum_3m_pct', 0),
                    'RSI': result.get('rsi', 0),
                    'Sharpe_Ratio': result.get('sharpe_ratio', 0),
                    'Max_Drawdown': result.get('max_drawdown_pct', 0),
                    'Up_Down_Ratio': result.get('up_down_ratio', 0),
                    'Data_Days': result.get('data_days', 0),
                    'Start_Date': result.get('start_date', ''),
                    'End_Date': result.get('end_date', ''),
                    'Analysis_Date': result.get('analysis_date', '')
                }
                csv_data.append(row)
            
            df = pd.DataFrame(csv_data)
            df.to_csv(csv_file, index=False)
            print(f"[OK] CSV export saved: {csv_file}")
            
        except Exception as e:
            logger.log(f"Could not create CSV export: {e}", "WARNING")

# ============================================================================
# MAIN PROGRAM - ENHANCED AND CORRECTED
# ============================================================================

def main():
    """Main 5x Penny Stock Hunter - Enhanced Version"""
    
    print("\n" + "=" * 80)
    print("5X PENNY STOCK HUNTER PRO - ENHANCED VERSION")
    print("=" * 80)
    print(f"Target: {CONFIG['target_multiplier']}x returns in {CONFIG['target_months']} months")
    print(f"Price Range: N{CONFIG['min_price']} - N{CONFIG['max_price']}")
    print(f"Minimum Data: {CONFIG['min_data_days']} trading days")
    print("=" * 80)
    
    start_time = datetime.now()
    logger.log("Analysis started")
    
    # Step 1: Check for data folder and files
    print("\n[STEP 1] Scanning for stock data...")
    
    if not os.path.exists(CONFIG['data_folder']):
        print(f"   Creating '{CONFIG['data_folder']}' folder...")
        os.makedirs(CONFIG['data_folder'])
        print(f"   [OK] Folder created")
        print(f"\n   ACTION REQUIRED:")
        print(f"   Please add your CSV files to the '{CONFIG['data_folder']}' folder")
        print(f"   Expected format: STOCKSYMBOL.csv (e.g., DANGOTE.csv)")
        print(f"   Required columns: Date, Close/Price, (optional: Open, High, Low, Volume)")
        logger.log("No data folder found - created new folder", "WARNING")
        return
    
    csv_files = [f for f in os.listdir(CONFIG['data_folder']) if f.lower().endswith('.csv')]
    
    if not csv_files:
        print(f"   [WARNING] No CSV files found in '{CONFIG['data_folder']}'")
        print(f"\n   ACTION REQUIRED:")
        print(f"   Please add CSV files with stock price data")
        print(f"   Format: STOCKSYMBOL.csv (e.g., DANGOTE.csv)")
        logger.log("No CSV files found in data folder", "WARNING")
        return
    
    print(f"   [OK] Found {len(csv_files)} CSV files")
    for f in csv_files[:5]:  # Show first 5
        print(f"       - {f}")
    if len(csv_files) > 5:
        print(f"       ... and {len(csv_files) - 5} more")
    
    # Step 2: Analyze each stock
    print(f"\n[STEP 2] Analyzing {len(csv_files)} stocks...")
    print("-" * 80)
    
    all_results = []
    scorer = FiveXScorer()
    successful = 0
    failed = 0
    
    for idx, csv_file in enumerate(csv_files, 1):
        # Extract stock name from filename
        stock_name = os.path.splitext(csv_file)[0]
        
        print(f"\n[{idx}/{len(csv_files)}] Processing {stock_name}...")
        
        # Load data
        df = load_stock_data(stock_name)
        
        if df is None:
            print(f"   [SKIP] Could not load data")
            failed += 1
            continue
        
        if len(df) < CONFIG['min_data_days']:
            print(f"   [SKIP] Insufficient data ({len(df)} days)")
            failed += 1
            continue
        
        # Score stock
        result = scorer.score_stock(stock_name, df)
        
        if result:
            all_results.append(result)
            
            # Generate detailed report
            ReportGenerator.generate_stock_report(result)
            
            # Generate charts
            ChartGenerator.generate_stock_charts(stock_name, df, result)
            
            print(f"   [OK] {result['rating']} | Score: {result['composite_score']:.1f}/100")
            print(f"        Price: N{result['current_price']:.2f} | 5x Prob: {result['prob_5x_pct']:.1f}%")
            successful += 1
        else:
            print(f"   [SKIP] Analysis failed")
            failed += 1
    
    print("\n" + "-" * 80)
    print(f"Analysis Complete: {successful} successful, {failed} failed/skipped")
    
    if not all_results:
        print("\n[ERROR] No stocks were successfully analyzed")
        print("Possible issues:")
        print("   - CSV files may have incorrect format")
        print("   - Prices may be outside the configured range")
        print("   - Insufficient historical data")
        logger.log("No stocks successfully analyzed", "ERROR")
        logger.save()
        return
    
    # Step 3: Generate master summary
    print(f"\n[STEP 3] Generating reports and summaries...")
    print("-" * 80)
    
    SummaryGenerator.generate_master_summary(all_results)
    
    # Step 4: Display final summary
    print("\n" + "=" * 80)
    print("ANALYSIS RESULTS - TOP 10 STOCKS")
    print("=" * 80)
    
    sorted_results = sorted(all_results, key=lambda x: x.get('composite_score', 0), reverse=True)
    
    print(f"\n{'Rank':<6}{'Stock':<15}{'Price':<12}{'Score':<10}{'5x Prob':<12}{'Rating':<15}")
    print("-" * 80)
    
    for i, result in enumerate(sorted_results[:10], 1):
        stock = result['stock'][:14]
        price = result['current_price']
        score = result['composite_score']
        prob = result['prob_5x_pct']
        rating = result['rating']
        
        print(f"{i:<6}{stock:<15}N{price:<11.2f}{score:<10.1f}{prob:<11.1f}%{rating:<15}")
    
    print("-" * 80)
    
    # Rating summary
    ratings = [r.get('rating', 'N/A') for r in all_results]
    strong_buys = ratings.count('STRONG BUY')
    buys = ratings.count('BUY')
    
    print(f"\nRATING SUMMARY:")
    print(f"   STRONG BUY: {strong_buys} stocks")
    print(f"   BUY: {buys} stocks")
    print(f"   Total Actionable: {strong_buys + buys} stocks")
    
    # Files created
    print(f"\nFILES CREATED:")
    print(f"   [1] Detailed reports  -> '{CONFIG['analysis_folder']}/'")
    print(f"   [2] Analysis charts   -> '{CONFIG['charts_folder']}/'")
    print(f"   [3] Master summary    -> '{CONFIG['results_folder']}/'")
    print(f"   [4] CSV export        -> '{CONFIG['results_folder']}/'")
    print(f"   [5] Quick reference   -> '{CONFIG['results_folder']}/quick_reference.txt'")
    
    # Execution time
    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()
    
    print(f"\nEXECUTION TIME: {duration:.1f} seconds")
    
    # Next steps
    print(f"\nNEXT STEPS:")
    print("   1. Open 'master_summary_*.txt' for complete overview")
    print("   2. Review individual stock reports for detailed analysis")
    print("   3. Study charts for visual confirmation")
    print("   4. Focus on STRONG BUY and BUY rated stocks")
    print("   5. Always use stop-losses (25-30% below entry)")
    print("   6. Position size: max 5-10% of portfolio per stock")
    
    print(f"\n" + "=" * 80)
    print("RISK WARNING")
    print("=" * 80)
    print("   * 5x targets are EXTREMELY AMBITIOUS and HIGH RISK")
    print("   * Penny stocks can lose 100% of value")
    print("   * This is statistical analysis, NOT financial advice")
    print("   * Only invest money you can afford to LOSE COMPLETELY")
    print("   * Always do your own research before trading")
    print("=" * 80 + "\n")
    
    # Save log
    logger.log(f"Analysis complete: {successful} stocks analyzed in {duration:.1f}s")
    logger.save()

# ============================================================================
# RUN THE PROGRAM
# ============================================================================

if __name__ == "__main__":
    main()