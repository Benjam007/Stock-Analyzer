"""Equity Lens NGX research universe (general sharing, no personal holdings).

Diversified sector watchlist for research/education. Inclusion is not a
recommendation. Personal portfolios, units and exit rules must never be
added here or to the public dashboard.
"""
SECTORS = {
    "Banks": ["ZENITHBANK", "GTCO", "UBA", "FIRSTHOLDCO", "ACCESSCORP", "FIDELITYBK", "STANBIC", "FCMB"],
    "Telecoms": ["MTNN", "AIRTELAFRI"],
    "Cement & industrials": ["DANGCEM", "BUACEMENT", "HBMNG"],
    "Consumer & food": ["BUAFOODS", "DANGSUGAR", "NASCON", "NESTLE", "NB", "GUINNESS", "UNILEVER", "PZ"],
    "Energy": ["DANGREF", "SEPLAT", "ARADEL", "OANDO"],
    "Energy & conglomerate": ["TRANSCORP"],
    "Insurance": ["INTENEGINS", "AIICO", "MANSARD", "NEM"],
    "Market infrastructure": ["NGXGROUP"],
    "Agriculture": ["PRESCO", "OKOMUOIL", "ZICHIS"],
}
WATCHLIST = [s for names in SECTORS.values() for s in names]
CASE_STUDIES = ["FIRSTHOLDCO", "ZICHIS", "SEPLAT"]
SECTOR_OF = {s: sector for sector, names in SECTORS.items() for s in names}

EVENT_RELATED_TICKERS = {
    "SEPLAT_TOE_CHAIR_2027": ["SEPLAT", "UBA", "TRANSCORP", "TRANSCORPHOTELS"],
}
EVENT_NOTES = {
    "SEPLAT": "Watch Heirs stake filings, related-party deals, dividend/capital allocation, oil price and valuation after run.",
    "UBA": "Elumelu-chaired bank; separate sentiment spillover from bank fundamentals.",
    "TRANSCORP": "Elumelu-chaired group read-through; watch related-party and capital-allocation links.",
    "TRANSCORPHOTELS": "Group sentiment read-through only; not a direct Seplat beneficiary.",
}
