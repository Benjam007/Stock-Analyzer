"""Benjamin's NGX research watchlist and case studies."""
WATCHLIST = [
    "ZENITHBANK", "UBA", "INTENEGINS", "GTCO", "MTNN",
    "BUACEMENT", "BUAFOODS", "DANGCEM", "DANGREF",
    "DANGSUGAR", "NASCON", "HBMNG", "NGXGROUP",
]
CASE_STUDIES = ["FIRSTHOLDCO", "ZICHIS", "SEPLAT"]
HOLDINGS = {"ZENITHBANK": 43, "UBA": 117, "INTENEGINS": 3500}
# INTENEGINS is an exit-watch position: cost 3.20, reminder 4.50,
# near-break-even reminder 3.35, 2x reference 6.40. No trade automation.
EXIT_WATCH = {"INTENEGINS": {"cost": 3.20, "remind_above": 4.50,
                              "remind_below": 3.35, "two_x": 6.40}}

# Event awareness: Tony Elumelu assumed Seplat chairmanship on
# 2027-01-01 after June 2026 succession announcement. Governance/control
# catalyst only, not a buy signal. He also chairs UBA and Transcorp.
EVENT_RELATED_TICKERS = {
    "SEPLAT_TOE_CHAIR_2027": ["SEPLAT", "UBA", "TRANSCORP", "TRANSCORPHOTELS"],
}
EVENT_NOTES = {
    "SEPLAT": "Watch Heirs stake filings, related-party deals, dividend/capital allocation, oil price and valuation after run.",
    "UBA": "Elumelu-chaired holding; separate sentiment spillover from bank fundamentals.",
    "TRANSCORP": "Elumelu-chaired group read-through; watch related-party and capital-allocation links.",
    "TRANSCORPHOTELS": "Group sentiment read-through only; not a direct Seplat beneficiary.",
}
