"""Crowd-cycle phases: who is buying, who is selling, price of joining late."""
from enum import Enum

class CrowdPhase(str, Enum):
    QUIET_ACCUMULATION = "Quiet accumulation"
    RECOGNITION = "Recognition"
    POPULARITY_MANIA = "Popularity / mania"
    DISTRIBUTION = "Distribution"
    CAPITULATION_NEGLECT = "Capitulation / neglect"
    UNKNOWN = "Unknown"

PHASE_GUIDANCE = {
    CrowdPhase.QUIET_ACCUMULATION: "Research deeper if valuation is defensible.",
    CrowdPhase.RECOGNITION: "Entry only with valuation and position-size discipline.",
    CrowdPhase.POPULARITY_MANIA: "Do not chase; early holders may be selling.",
    CrowdPhase.DISTRIBUTION: "Reduce per prewritten rules; check insider net flow.",
    CrowdPhase.CAPITULATION_NEGLECT: "Reassess from valuation, not the old peak.",
    CrowdPhase.UNKNOWN: "Insufficient evidence; do not label from price alone.",
}
