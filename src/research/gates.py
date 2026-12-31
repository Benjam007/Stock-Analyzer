"""Hard gates applied before any scoring. Sentiment cannot override them."""
from dataclasses import dataclass, field
from .labels import ResearchLabel

@dataclass
class GateResult:
    passed: bool
    label: ResearchLabel
    reasons: list = field(default_factory=list)

def liquidity_flag(value_traded_ngn, min_value_traded=5_000_000):
    if value_traded_ngn is None:
        return "unknown"
    return "liquid" if value_traded_ngn >= min_value_traded else "thin"

def apply_gates(*, has_fundamentals, liquidity, dilution_event=False,
                distress=False, data_conflict=False):
    reasons = []
    if data_conflict:
        reasons.append("vendor price conflict unresolved")
    if not has_fundamentals:
        reasons.append("fundamentals not verified from filings")
    if liquidity in ("thin", "unknown"):
        reasons.append(f"liquidity {liquidity}")
    if dilution_event:
        reasons.append("dilution/corporate action needs review")
    if distress:
        reasons.append("financial distress flag")
    if data_conflict or not has_fundamentals:
        return GateResult(False, ResearchLabel.INSUFFICIENT_DATA, reasons)
    if distress or dilution_event:
        return GateResult(False, ResearchLabel.AVOID, reasons)
    if liquidity != "liquid":
        return GateResult(False, ResearchLabel.WATCH, reasons)
    return GateResult(True, ResearchLabel.RESEARCH_DEEPER, reasons)
