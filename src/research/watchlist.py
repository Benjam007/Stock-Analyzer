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
