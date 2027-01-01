"""Nigerian equity research assistant core (stdlib only, no API keys)."""
from .labels import ResearchLabel, Confidence
from .consensus import price_consensus, volume_consensus
from .sheet import build_row, build_sheet
from .watchlist import (
    WATCHLIST, CASE_STUDIES, SECTORS, SECTOR_OF,
    EVENT_RELATED_TICKERS, EVENT_NOTES,
)

__all__ = ["ResearchLabel", "Confidence", "price_consensus",
           "volume_consensus", "build_row", "build_sheet",
           "WATCHLIST", "CASE_STUDIES", "SECTORS", "SECTOR_OF",
           "EVENT_RELATED_TICKERS", "EVENT_NOTES"]
