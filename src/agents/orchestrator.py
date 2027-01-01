import os
import json
import time
import requests
import xml.etree.ElementTree as ET
import pandas as pd
import numpy as np
from datetime import datetime
from typing import Dict, Any, List, Optional

from src.agents.base_agent import BaseAgent, ProviderRateLimitError
from src.agents.technical_agent import TechnicalAgent
from src.agents.fundamental_agent import FundamentalAgent
from src.agents.sentiment_agent import SentimentAgent
from src.agents.risk_agent import RiskAgent
import math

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
Your job is to synthesize reports from Technical, Fundamental, Sentiment, and Risk agents into a unified, high-level investment memo.
Your final memo must be formatted in clean Markdown, look extremely premium, and include:

1. **Executive Summary**: Core thesis (Buy/Hold/Sell/Strong Buy/Strong Sell) and key reasons.
2. **Technical Setup & Action Plan**: Precise entry ranges, target 1 & 2, and stop-loss levels.
3. **Fundamental Health vs. Sector**: Brief verdict on financial strength and valuation.
4. **Sentiment & Market Narrative**: What the news flows and public sentiment suggest.
5. **Risk Warnings & Guidelines**: Standardized risk description and size/execution guidelines.

Also, you MUST output a final JSON metadata block at the very end of your response, enclosed in ```json and ```, with these exact keys:
{
  "recommendation": "Strong Buy" | "Buy" | "Hold" | "Sell" | "Strong Sell",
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
        self.technical_agent = TechnicalAgent(model_name)
        self.fundamental_agent = FundamentalAgent(model_name)
        self.sentiment_agent = SentimentAgent(model_name)
        self.risk_agent = RiskAgent(model_name)
        
    def fetch_news_headlines(self, symbol: str, name: str, is_ngx: bool) -> str:
        """Fetch recent news RSS from Google News (free, no API key)."""
        print(f"  Fetching news for {symbol}...")
        query = f"{name} OR {symbol}"
        if is_ngx:
            query += " NGX OR Nigeria"
        else:
            query += " stock"
            
        url = f"https://news.google.com/rss/search?q={requests.utils.quote(query)}&hl=en-US&gl=US&ceid=US:en"
        
        try:
            response = requests.get(url, timeout=10, verify=False)
            if response.status_code == 200:
                root = ET.fromstring(response.content)
                headlines = []
                for item in root.findall('.//item')[:15]:
                    title = item.find('title').text
                    pub_date = item.find('pubDate').text
                    headlines.append(f"- [{pub_date}] {title}")
                
                if headlines:
                    return "\n".join(headlines)
        except Exception as e:
            print(f"  [WARNING] Could not fetch news: {e}")
            
        return "No recent news headlines found."

    def calculate_technical_metrics(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Calculate technical indicators in python."""
        close = df['Close'].values
        high = df['High'].values
        low = df['Low'].values
        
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
        pct_change = df['Close'].pct_change().dropna()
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

    def fetch_fundamental_data(self, symbol: str, is_ngx: bool) -> str:
        """Fetch fundamental data from yfinance (for US) or write sector benchmarks (for NGX)."""
        if is_ngx:
            # We don't have direct API for NGX fundamentals, so output a descriptive helper
            return f"""Stock: {symbol} (Nigerian Exchange - Lagos)
Sector-based details:
- Due to NGX limits, fundamental score is derived from sector benchmarks, market cap rankings, and historical price stability.
- Typical Bank Valuation (P/E): 2.0 - 5.0 (undervalued relative to globals).
- Typical Dividend Yields: 4% - 12% (highly profitable).
- Financial Health: Subject to Central Bank of Nigeria capitalization thresholds.
"""
        
        # For US, query yfinance
        try:
            import yfinance as yf
            from curl_cffi.requests import Session as CurlSession
            session = CurlSession(verify=False, impersonate="chrome")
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

    def run_stock_analysis(self, symbol: str, name: str, df: pd.DataFrame, is_ngx: bool) -> Dict[str, Any]:
        """Run the full multi-agent pipeline on a stock."""
        print(f"\nAnalyzing stock: {symbol} - {name}...")
        
        # 1. Technical indicators
        tech_metrics = self.calculate_technical_metrics(df)
        tech_summary = f"""Current Price: {tech_metrics['current_price']:.2f}
20-day Simple Moving Average: {tech_metrics['sma_20']:.2f}
50-day Simple Moving Average: {tech_metrics['sma_50']:.2f}
200-day Simple Moving Average: {tech_metrics['sma_200']:.2f}
Relative Strength Index (RSI-14): {tech_metrics['rsi']:.2f}
MACD Line: {tech_metrics['macd']:.4f}
MACD Signal Line: {tech_metrics['macd_signal']:.4f}
MACD Histogram: {tech_metrics['macd_hist']:.4f}
Annualized Historical Volatility: {tech_metrics['volatility']:.2f}%
Monte Carlo Probability of reaching 10% upside in 30 days: {tech_metrics['mc_prob_15pct_up']:.1f}%
30-day Low: {tech_metrics['min_30d']:.2f}
30-day High: {tech_metrics['max_30d']:.2f}
"""
        # Call Technical Agent
        print("  Running Technical Agent...")
        tech_report = self.technical_agent.analyze(symbol, tech_summary)
        
        # 2. Fundamental details
        print("  Running Fundamental Agent...")
        fundamental_summary = self.fetch_fundamental_data(symbol, is_ngx)
        fund_report = self.fundamental_agent.analyze(symbol, fundamental_summary)
        
        # 3. Sentiment details
        print("  Running Sentiment Agent...")
        news_headlines = self.fetch_news_headlines(symbol, name, is_ngx)
        sent_report = self.sentiment_agent.analyze(symbol, news_headlines)
        
        # 4. Risk details
        print("  Running Risk Agent...")
        risk_summary = f"""**Technical Factors**:
- Volatility: {tech_metrics['volatility']:.2f}%
- Price Range: 30d range [{tech_metrics['min_30d']:.2f} - {tech_metrics['max_30d']:.2f}]

**Fundamental Factors**:
{fundamental_summary}

**Sentiment Tone**:
{sent_report[:500]}...
"""
        risk_report = self.risk_agent.analyze(symbol, risk_summary)
        
        # 5. Narrative integration
        print("  Running Narrative Agent (Orchestrator)...")
        pipeline_context = f"""
### Technical Analysis Report:
{tech_report}

### Fundamental Analysis Report:
{fund_report}

### Sentiment Analysis Report:
{sent_report}

### Risk Analysis Report:
{risk_report}
"""
        narrative_report = self.run(pipeline_context, temperature=0.2)
        
        # Extract the JSON block from the narrative report
        json_meta = {}
        try:
            if "```json" in narrative_report:
                parts = narrative_report.split("```json")
                json_str = parts[1].split("```")[0].strip()
                json_meta = json.loads(json_str)
            elif "{" in narrative_report:
                # Fallback if markdown block is missing
                start = narrative_report.find("{")
                end = narrative_report.rfind("}") + 1
                json_str = narrative_report[start:end]
                json_meta = json.loads(json_str)
        except Exception as e:
            print(f"  [WARNING] Could not parse metadata block: {e}")
            
        # Parse output metadata, fallbacks if missing
        rec = json_meta.get("recommendation", "Hold")
        overall = json_meta.get("overall_rating", 5)
        
        # Create standard detail response
        return {
            "symbol": symbol,
            "name": name,
            "market": "NGX" if is_ngx else "US",
            "price": tech_metrics["current_price"],
            "change_pct": float(df['Change_Pct'].iloc[-1]) if 'Change_Pct' in df.columns and len(df) > 0 else 0.0,
            "rsi": tech_metrics["rsi"],
            "volatility": tech_metrics["volatility"],
            "recommendation": rec,
            "overall_rating": overall,
            "technical_score": json_meta.get("technical_score", 5),
            "fundamental_score": json_meta.get("fundamental_score", 5),
            "sentiment_score": json_meta.get("sentiment_score", 5),
            "risk_score": json_meta.get("risk_score", 5),
            "entry_range": json_meta.get("entry_range", "N/A"),
            "target_1": json_meta.get("target_1", "N/A"),
            "target_2": json_meta.get("target_2", "N/A"),
            "stop_loss": json_meta.get("stop_loss", "N/A"),
            "report_md": narrative_report,
            "price_history": df.tail(100)[['Date', 'Close', 'Volume']].to_dict('records')
        }
        
    def _write_status(self, output_folder, status, analysed, total, reason=""):
        try:
            os.makedirs(output_folder, exist_ok=True)
            with open(os.path.join(output_folder,"status.json"),"w",encoding="utf-8") as f:
                json.dump({"status":status,"analysed":analysed,"total":total,"reason":reason,
                           "generated_at":datetime.utcnow().isoformat()+"Z"},f,indent=2)
        except Exception as e: print(f"[WARNING] Could not write status.json: {e}")

    def batch_process(self, stocks_list: List[Dict[str, Any]], data_folder: str, output_folder: str):
        """Batch process a list of stocks, generating JSON files for the dashboard."""
        os.makedirs(os.path.join(output_folder, "details"), exist_ok=True)
        
        summary_items = []
        for stock in stocks_list:
            symbol = stock['symbol']
            name = stock['name']
            is_ngx = stock['is_ngx']
            
            csv_path = os.path.join(data_folder, f"{symbol}.csv")
            if not os.path.exists(csv_path):
                print(f"[WARNING] CSV not found for {symbol} at {csv_path}. Skipping.")
                continue
                
            try:
                # Load CSV
                df = pd.read_csv(csv_path)
                df['Date'] = pd.to_datetime(df['Date'], format='mixed')
                
                # Run full analysis
                stock_result = self.run_stock_analysis(symbol, name, df, is_ngx)
                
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
                
                # Add to batch summary list
                summary_items.append({
                    "symbol": stock_result["symbol"],
                    "name": stock_result["name"],
                    "market": stock_result["market"],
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
                    "stop_loss": stock_result["stop_loss"]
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

        # Write summary file
        summary_filepath = os.path.join(output_folder, "summary.json")
        cleaned_summary = clean_nan(summary_items)
        with open(summary_filepath, 'w', encoding='utf-8') as f:
            json.dump(cleaned_summary, f, indent=2)
        print(f"\n[SUMMARY SAVED] {summary_filepath}")
