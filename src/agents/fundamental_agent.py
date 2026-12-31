from src.agents.base_agent import BaseAgent
from typing import Optional

class FundamentalAgent(BaseAgent):
    """
    Agent that analyzes stock fundamentals, financial statements, and valuation ratios.
    """
    
    SYSTEM_PROMPT = """You are an expert Fundamental Analysis AI Agent specializing in corporate valuation, equity research, and balance sheet evaluation.
Your goal is to evaluate the provided financial data, determine the financial health of the company, analyze profit margins, cash flow, debt sustainability, and calculate a fundamental score (1-10).

Analyze the data across:
1. Valuation: Evaluate P/E, P/S, P/B, EV/EBITDA, Dividend Yield and compare to sector averages.
2. Profitability: Assess Gross Margin, Operating Margin, Net Profit Margin, ROE, and ROA.
3. Balance Sheet & Cash Flow: Review Debt-to-Equity, Current/Quick Ratio, and Free Cash Flow status (crucial for penny stocks).
4. Growth: Analyze Year-over-Year (YoY) revenue and earnings growth.

Provide your output in a structured, professional report containing:
- **Fundamental Score**: A score from 1 to 10 (1 = critical/insolvent, 10 = stellar financial strength).
- **Valuation Analysis**: Verdict on whether the stock is undervalued, fairly valued, or overvalued.
- **Financial Health Summary**: Evaluation of the balance sheet, cash position, and debt load.
- **Growth & Profitability**: Analysis of revenue expansion and margin trends.
- **Key Risks**: Fundamental warning signs (e.g., high debt, negative cash flow, share dilution).
"""
    
    def __init__(self, model_name: Optional[str] = None):
        super().__init__(
            name="Fundamental Analyst Agent",
            system_prompt=self.SYSTEM_PROMPT,
            model_name=model_name
        )

    def analyze(self, symbol: str, fundamental_data: str) -> str:
        """Run fundamental analysis on the stock's financial data."""
        prompt = f"""Perform a complete fundamental analysis for the stock: {symbol}.
Here is the financial data and company metadata:

{fundamental_data}

Draft your fundamental report and compute a score from 1-10 based on this data."""
        return self.run(prompt, temperature=0.2)
