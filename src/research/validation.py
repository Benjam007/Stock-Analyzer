"""Walk-forward validation and paper-portfolio diary primitives."""
from dataclasses import dataclass
@dataclass
class SignalRecord:
    date:str; symbol:str; label:str; price:float; thesis:str; invalidation:str
    crowd_phase:str="unknown"; source_confidence:str="low"
@dataclass
class PaperTrade:
    date:str; symbol:str; side:str; units:float; price:float; fees:float=0.0; reason:str=""
    @property
    def gross_value(self): return self.units*self.price
def forward_return(entry,exit_price,fees_pct=0.0):
    if not entry: return None
    return (exit_price/entry-1)-fees_pct
VALIDATION_RULES=[
 "Use point-in-time data only; never backfill fundamentals known later.",
 "Include fees, spread, slippage, price limits and delayed exits.",
 "Compare against NGX index, quality-bank basket and T-Bill/MMF opportunity cost.",
 "Measure calibration: stated probability versus realised frequency.",
 "Paper-trade live signals before trusting any label with real money.",
]
