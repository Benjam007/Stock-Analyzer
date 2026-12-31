# Rebuild Plan: Nigerian Equity Research Assistant

> Phase 1: documentation and reframe only. No code behaviour changes in this phase.

## Purpose

Stock-Analyzer is being rebuilt from a penny-stock hunter into a **Nigerian Equity Research Assistant**.

Core question:

> Which Nigerian companies are good businesses, reasonably priced, liquid enough to exit, and showing a verified reason to research now?

This project is for **research and education only**. It is not financial advice, does not guarantee returns, and must not present scores as buy or sell instructions.

## Three lenses

- **Fundamental analysis: what to buy.** Business quality, earnings, cash flow, debt, dividends, governance and valuation.
- **Technical analysis: when.** Trend, support, resistance, volume, momentum and exhaustion.
- **Sentiment and ownership flow: who is moving.** Insider and significant-shareholder buying or selling, news, crowd phase and distribution risk.

Sentiment can raise a stock to Research deeper. It cannot override quality, valuation, liquidity or dilution gates.

## Outputs

Replace Strong Buy / Buy labels with evidence labels:

- **Watch**
- **Research deeper**
- **Entry zone**
- **Avoid / Too risky**
- **Insufficient data**

Every output should show evidence, risks, invalidation points and the next verification step.

## Multi-source data consensus

Recent, reliable data was the main limitation of the original project. The rebuild uses multi-source input and trusts fields more when sources agree.

- **Kobo Terminal and Mansa API** are treated as one pipeline, not two independent confirmations.
- **NGN Market** is the independent vendor check.
- **NGX filings and company disclosures** are the source of truth for material facts such as dividends, shares outstanding, corporate actions and director dealings.

Rules:

- Price consensus requires agreement within 0.5% at a comparable timestamp, or confirmation from the completed NGX close.
- Volume and value traded need closing-data comparison; intraday volume can conflict.
- Shares outstanding, dividends and corporate actions must be checked against filings when they affect a decision.
- Material disagreement is labelled **Conflict** and scoring is paused until checked.
- Raw vendor responses should be stored with vendor, endpoint, retrieval time and trade date. Consensus values are derived fields, never replacements for raw evidence.
- No API keys or secrets belong in this repository. Use local environment variables or approved secret storage.

## Hard gates before scoring

1. Liquidity and exit ability
2. Profitability and cash flow
3. Debt and recapitalisation risk
4. Dilution and corporate actions
5. Valuation against sector and history
6. Dividend sustainability
7. Governance and regulatory red flags
8. Position-size limit and emergency-fund gate for personal use

## Crowd cycle

1. Quiet accumulation
2. Recognition
3. Popularity or mania
4. Distribution
5. Capitulation or neglect

The key timing questions are: which phase are we in, who is buying, who is selling, and what price are we being asked to pay for joining late?

## Phases

1. **Documentation and reframe** (this phase)
2. Data layer: multi-source consensus, raw snapshots, conflict flags
3. Research outputs and gates: quality, valuation, liquidity, dilution
4. Insider flow, news log and crowd-phase evidence
5. Validation: walk-forward backtests, fees, spreads, slippage, price limits, calibration and paper portfolio
6. Engineering and security cleanup: pinned dependencies, tests, SSL and API-key handling, generated artefact policy
7. Dashboard redesign around evidence, risk and missing data

## Guardrails

- No Strong Buy labels until validation supports them.
- No LLM-invented targets or stop-losses. Deterministic code calculates metrics; language models may summarise evidence and flag missing data.
- No trades from sentiment alone.
- Generated reports are educational artefacts, not proof of an investment edge.
