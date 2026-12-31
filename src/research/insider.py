"""Insider / significant-shareholder flow schema.

Reconcile gross buys, gross sells and net flow. Classify acquisition
route (open market, rights issue, transfer, private placement) before
scoring sentiment. Verify material trades in NGX filing PDFs.
"""
from dataclasses import dataclass

@dataclass
class InsiderTrade:
    ticker: str
    dealing_date: str | None
    disclosure_date: str | None
    person: str | None
    role: str | None
    side: str  # buy | sell | unknown
    shares: float | None
    price: float | None
    route: str = "unknown"
    source_url: str | None = None

    @property
    def value(self):
        if self.shares is None or self.price is None:
            return None
        return self.shares * self.price

def net_flow(trades):
    buys = sum(t.shares or 0 for t in trades if t.side == "buy")
    sells = sum(t.shares or 0 for t in trades if t.side == "sell")
    return {"gross_buys": buys, "gross_sells": sells, "net": buys - sells}
