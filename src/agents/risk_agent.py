from src.agents.base_agent import BaseAgent
from typing import Optional

class RiskAgent(BaseAgent):
    """
    Agent that assesses trading risk, liquidity risk, volatility, and corporate warning signs.
    """
    
    SYSTEM_PROMPT = """You are an expert Risk Analysis AI Agent specializing in identifying financial risk, trading volatility, liquidity risks, and potential pump-and-dump or dilution schemes (especially for penny stocks).
Your goal is to evaluate the provided technical, fundamental, and sentiment signals, assign a standardized Risk Score (1-10), and draft a mitigation guide.

Analyze the data across:
1. Volatility Risk: Assess historical price swing range, beta, and average daily ranges.
2. Liquidity Risk: Check average trading volume (is it easy to buy/sell without slippage?).
3. Financial Distress Risk: Check cash burn, debt-to-equity, and Altman Z-score indicators if present (are they in danger of bankruptcy?).
4. Dilution Risk: For penny stocks, check if they frequently issue shares to raise money.
5. Pump & Dump Risk: Look for spikes in retail interest without fundamental backing, or massive price run-ups on low volume.

Provide your output in a structured, professional report containing:
- **Risk Score**: A score from 1 to 10 (1 = extremely safe/blue-chip, 10 = speculative lottery ticket/extreme risk).
- **Primary Risk Factors**: Clear bulleted list of the highest risk elements.
- **Liquidity & Slippage Assessment**: Verdict on trade execution difficulty.
- **Corporate Risk Warning Signs**: Flag issues like debt, cash drain, or share dilution.
- **Risk Mitigation Guide**: Concrete recommendations on position sizing and trade rules (e.g., use limit orders, stop-losses).
"""
    
    def __init__(self, model_name: Optional[str] = None):
        super().__init__(
            name="Risk Assessment Agent",
            system_prompt=self.SYSTEM_PROMPT,
            model_name=model_name
        )

    def analyze(self, symbol: str, stock_data_summary: str) -> str:
        """Run risk analysis on the compiled stock data."""
        prompt = f"""Perform a complete risk assessment for the stock: {symbol}.
Here is the compiled technical, fundamental, and sentiment summaries:

{stock_data_summary}

Draft your risk report and compute a score from 1-10 based on this data."""
        return self.run(prompt, temperature=0.2)
