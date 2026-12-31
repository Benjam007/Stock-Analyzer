"""Research output labels. No buy/sell instruction is emitted."""
from enum import Enum

class ResearchLabel(str, Enum):
    WATCH = "Watch"
    RESEARCH_DEEPER = "Research deeper"
    ENTRY_ZONE = "Entry zone"
    AVOID = "Avoid / Too risky"
    INSUFFICIENT_DATA = "Insufficient data"

class Confidence(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    CONFLICT = "Conflict"
