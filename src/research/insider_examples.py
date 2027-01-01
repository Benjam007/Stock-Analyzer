"""Public case-study examples only. Verify every live trade in the NGX filing."""
EXAMPLES=[
 {"symbol":"FIRSTHOLDCO","pattern":"strategic accumulation","lesson":"Big-buyer flow can lift price; late followers face squeeze and reversal risk."},
 {"symbol":"ZICHIS","pattern":"mania then distribution","lesson":"CEO sale near the peak is a warning; bonus-adjusted prices are mandatory."},
 {"symbol":"SEPLAT","pattern":"strategic stake building","lesson":"Classify block/transfer purchases separately from open-market accumulation."},
 {"symbol":"CHAMS","pattern":"buy headline, net selling","lesson":"Reconcile gross buys, gross sells and net flow before scoring sentiment."},
]

EVENTS=[
 {
  "date":"2026-12-30",
  "symbol":"FIRSTHOLDCO",
  "event":"Otedola (Calvados) bought 114,820,080 shares at NGN109.99, reported stake about 26.95%",
  "classification":"strategic accumulation / control catalyst",
  "signal":"Research deeper at most; not a buy signal",
  "related_tickers":["FIRSTHOLDCO","ZENITHBANK","GTCO","UBA","ACCESSCORP"],
  "watch":["further insider filings","stake vs control thresholds","free float / squeeze","valuation after run","dividend and capital policy"],
 },
 {
  "date":"2027-01-01",
  "symbol":"SEPLAT",
  "event":"Tony Elumelu assumed Seplat chairmanship",
  "announced":"2026-06",
  "classification":"governance/control catalyst",
  "signal":"Research deeper at most; not a buy signal",
  "stake_note":"Heirs about 20.07% initially, reported about 22.05% later; verify latest NGX disclosure",
  "related_tickers":["SEPLAT","UBA","TRANSCORP","TRANSCORPHOTELS"],
  "watch":["insider filings","related-party transactions","dividend/capital allocation","oil price","valuation after run","liquidity/free float"],
 },
]
