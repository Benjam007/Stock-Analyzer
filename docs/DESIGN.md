# Equity Lens — Design Direction

Chosen name: **Equity Lens**. NGX-first today, with a name that can expand to US equities in the future.
Alternatives considered: NGX Research Desk, Naija Market Lens, Equity Lens NG.

Reference-led refresh: dark fintech surfaces, black/navy panels, lime accent,
rounded cards, green/red sparklines, blue/violet hero gradient, mobile bottom
navigation, desktop sidebar and market-overview strip.

Stitch project created for exploration: Stock-Analyzer NGX Research Dashboard.
The production dashboard was implemented directly in React/CSS from the
references and Stitch taste guidance; no generated screen was claimed.

Rules: no fake live prices, no buy/sell calls, research labels only
(Watch, Research deeper, Entry zone, Avoid, Insufficient data), and a visible
research/education disclaimer.


## Stitch mobile screen, 2027-01-01

Stitch project `3125668401517694805` ("Stock-Analyzer NGX Research Dashboard"), design system `assets/6c0c231f1ef942b3a2713bc7eea2137f` ("NGX Terminal"), generated mobile screen `b768d75e75cb445abaa49ea14c695b2d` ("Equity Lens - Home"). The generated screen fixes Benjamin's phone screenshot overflow with a contained single column, 16px margins, wrapped stale banner, two-column KPI tiles, wrapped filter chips and contained bottom navigation. Dashboard CSS implements those rules with `minmax(0,1fr)` grids and `min-width:0` children so content cannot widen past the viewport.
