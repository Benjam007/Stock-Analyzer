"""Separate quality/valuation scores. No single magic score, no Buy labels."""
def clamp(x): return max(0.0,min(100.0,x))
def quality_score(f):
    if f.completeness()<0.6: return None
    score=50.0
    if f.eps and f.eps>0: score+=15
    if f.operating_cash_flow and f.operating_cash_flow>0: score+=15
    if f.total_debt is not None and f.equity and f.equity>0:
        score += 10 if f.total_debt/f.equity<1 else -10
    if f.dividend_per_share and f.eps and f.eps>0 and f.dividend_per_share/f.eps<=0.8: score+=10
    return clamp(score)
def valuation_score(price,f,treasury_yield=0.1772):
    if not price or not f.eps or f.eps<=0: return None
    pe=price/f.eps; earnings_yield=f.eps/price
    score=50 + (earnings_yield-treasury_yield)*150
    if f.book_value_per_share and f.book_value_per_share>0:
        pb=price/f.book_value_per_share
        score += 10 if pb<1 else (-10 if pb>3 else 0)
    if f.dividend_per_share:
        score += min(15,(f.dividend_per_share/price)*100)
    return clamp(score)
def research_label(quality,valuation,liquidity_ok,conflict=False):
    if conflict or quality is None or valuation is None: return "Insufficient data"
    if not liquidity_ok: return "Avoid"
    if quality>=70 and valuation>=65: return "Entry zone"
    if quality>=60 and valuation>=50: return "Research deeper"
    return "Watch"
