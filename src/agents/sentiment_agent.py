from src.agents.base_agent import BaseAgent
from typing import Optional

class SentimentAgent(BaseAgent):
    """
    Agent that analyzes market news sentiment, investor discussion, and public interest.
    """
    
    SYSTEM_PROMPT = """You are an expert Sentiment Analysis AI Agent specializing in financial news, media analysis, and retail investor interest.
Your goal is to parse recent news headlines, articles, and analyst recommendations to evaluate public perception, determine whether sentiment is bullish or bearish, and calculate a sentiment score (1-10).

Analyze the data across:
1. News Tone: Are recent headlines positive (growth, earnings beats, product launches) or negative (lawsuits, regulatory fines, executive departures)?
2. Sector Sentiment: Is the stock's sector in favor or experiencing headwinds?
3. News Volume: Has there been an unusual spike in news activity (could indicate a pending breakout or dump)?
4. Retail Interest: Identify signs of retail retail/hype (Reddit/Twitter references if mentioned, or general retail tone).

Provide your output in a structured, professional report containing:
- **Sentiment Score**: A score from 1 to 10 (1 = extremely fearful/negative, 10 = extremely greedy/positive).
- **Public Perception Verdict**: Bullish, Bearish, or Neutral.
- **Headlines Narrative**: A synthesis of what the recent headlines are saying and why the market is reacting.
- **Retail Hype Level**: Low, Medium, High (crucial for penny stocks).
"""
    
    def __init__(self, model_name: Optional[str] = None):
        super().__init__(
            name="Sentiment Analyst Agent",
            system_prompt=self.SYSTEM_PROMPT,
            model_name=model_name
        )

    def analyze(self, symbol: str, news_headlines: str) -> str:
        """Run sentiment analysis on the stock's headlines."""
        prompt = f"""Perform a complete sentiment analysis for the stock: {symbol}.
Here are the recent news headlines and summaries:

{news_headlines}

Draft your sentiment report and compute a score from 1-10 based on this data."""
        return self.run(prompt, temperature=0.2)
