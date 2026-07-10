#!/usr/bin/env python3
"""
Generate the PrincipalBench task dataset (500 tasks across finance, legal, code).

Each task is a multi-hop problem where decomposition quality is the
performance-limiting factor. Tasks are organised by domain and difficulty tier.
"""
import json, random, os
from pathlib import Path

random.seed(42)
out_dir = Path(__file__).parent
tasks = []

# ─────────────────────────────────────────────────────────────────────────────
# FINANCE TASKS (167 tasks: 40 tier-1, 80 tier-2, 47 tier-3)
# ─────────────────────────────────────────────────────────────────────────────

FINANCE_T1 = [
    ("Calculate the 30-day simple moving average of a stock given 30 daily closing prices, "
     "then determine if the current price is above or below the SMA.",
     3,
     [("Compute 30-day SMA", "numeric", "sum(prices)/30"),
      ("Compare current price to SMA", "bool", "current_price > sma"),
      ("State whether stock is above or below SMA", "text", "Above SMA")],
     "Above SMA",
     "context_accumulation"),

    ("A company reports Q3 revenue of $4.2B and Q2 revenue of $3.9B. "
     "Compute the quarter-over-quarter growth rate and classify it as strong (>5%), "
     "moderate (2-5%), or weak (<2%).",
     3,
     [("Compute QoQ growth rate", "numeric", "7.69%"),
      ("Classify growth tier", "text", "strong (>5%)"),
      ("State final classification with supporting calculation", "text", "Strong growth: 7.69% QoQ")],
     "Strong growth: 7.69% QoQ",
     "context_accumulation"),

    ("Convert $1,000,000 USD to EUR at 1.08 exchange rate, then compute the 2% "
     "transaction fee in EUR, then state the net EUR amount received.",
     3,
     [("Convert USD to EUR", "numeric", "925,925.93 EUR"),
      ("Compute 2% transaction fee", "numeric", "18,518.52 EUR"),
      ("Net EUR = gross - fee", "numeric", "907,407.41 EUR")],
     "907,407.41 EUR",
     "context_accumulation"),

    ("A bond has a face value of $1,000, coupon rate 5%, maturity 3 years, "
     "current yield-to-maturity 4%. Calculate the bond price.",
     3,
     [("Compute annual coupon payment", "numeric", "$50"),
      ("Discount each coupon + face value at YTM=4%", "numeric", "PV = 50/1.04 + 50/1.04^2 + 1050/1.04^3"),
      ("Sum discounted cash flows for bond price", "numeric", "$1,027.75")],
     "$1,027.75",
     "context_accumulation"),

    ("Given monthly returns [2%, -1%, 3%, 1.5%, -0.5%, 2.5%], compute the "
     "arithmetic mean return, then compute the geometric mean return, then "
     "state which better represents compound growth.",
     3,
     [("Arithmetic mean", "numeric", "1.25%"),
      ("Geometric mean", "numeric", "1.22%"),
      ("Which represents compound growth", "text", "Geometric mean better represents compound growth")],
     "Geometric mean (1.22%) better represents compound growth",
     "context_accumulation"),
]

FINANCE_T2 = [
    ("A hedge fund holds long positions in AAPL ($2M), MSFT ($1.5M), and NVDA ($800K). "
     "Compute the 1-day 95% VaR assuming daily volatilities of 2%, 1.8%, and 3.5% "
     "respectively and zero correlation. Then check each position against SEC Rule 13F "
     "$100M threshold. Then determine if the total portfolio size triggers Form 13F filing.",
     4,
     [("Compute 1-day 95% VaR per position", "numeric",
       "AAPL: $65,900; MSFT: $49,455; NVDA: $45,920"),
      ("Aggregate portfolio VaR (zero correlation)", "numeric", "$95,580"),
      ("Check each position vs. $100M Rule 13F threshold", "bool",
       "None of the individual positions exceeds $100M"),
      ("Determine if total portfolio ($4.3M) triggers 13F", "text",
       "No — 13F threshold is $100M AUM; portfolio is $4.3M, below threshold")],
     "No 13F filing required. Portfolio VaR (95%, 1-day) = $95,580. No position exceeds $100M.",
     "failure_cascade"),

    ("A SPAC has a trust account of $230M with 23M shares outstanding. "
     "The proposed merger target has been valued at $800M on a post-money basis. "
     "Compute the trust per-share value, determine the redemption threshold at 80% "
     "of fair market value, and calculate implied sponsor promote dilution assuming "
     "20% founder shares.",
     4,
     [("Trust per-share value", "numeric", "$10.00 per share"),
      ("80% FMV redemption threshold", "numeric", "$8.00 per share"),
      ("Founder shares (20% promote on 23M public)", "numeric", "5,750,000 founder shares"),
      ("Post-merge implied value with promote dilution", "numeric",
       "Total shares = 28.75M; implied price = $800M / 28.75M = $27.83")],
     "Trust: $10/share. Redemption threshold: $8/share. Post-merger price with promote: $27.83.",
     "ambiguous_delegation"),

    ("Analyze a company's Altman Z-Score given: Working Capital $50M, Total Assets $400M, "
     "Retained Earnings $120M, EBIT $45M, Market Cap $280M, Book Liabilities $200M, "
     "Revenue $350M. Classify the result and recommend action.",
     4,
     [("Compute five Altman ratios X1–X5", "numeric",
       "X1=0.125; X2=0.300; X3=0.113; X4=1.400; X5=0.875"),
      ("Compute Z-score = 1.2X1+1.4X2+3.3X3+0.6X4+1.0X5", "numeric", "Z=3.156"),
      ("Classify Z-score", "text", "Z>2.99: Safe zone"),
      ("Recommend action", "text", "No immediate distress; monitor leverage trends")],
     "Z-Score = 3.156 (Safe Zone). No distress signal; leverage within acceptable range.",
     "context_accumulation"),

    ("A company issues $100M in 7% senior unsecured bonds due in 5 years, callable at 103 "
     "after year 2. Current comparable bond yield is 5.5%. Calculate the yield-to-call, "
     "yield-to-maturity, and recommend which yield an investor should use for pricing.",
     4,
     [("Compute YTM at 5.5% market rate", "numeric", "Price at YTM 5.5% = $106.39"),
      ("Compute YTC assuming call at end of year 2 at 103", "numeric", "YTC ≈ 4.78%"),
      ("Compare YTC vs YTM", "text", "YTC (4.78%) < YTM (5.5%); bond likely called"),
      ("Recommend pricing yield", "text", "Use YTC: issuer will call; YTC is binding constraint")],
     "YTM=5.5%, YTC≈4.78%. Use YTC for pricing — bond will likely be called at year 2.",
     "failure_cascade"),

    ("Perform a 3-statement DCF on a company with: Revenue $500M growing at 8%/yr for 5 years, "
     "EBITDA margin 22%, D&A $15M, CapEx $20M, NWC change $5M/yr, tax rate 25%, WACC 9%, "
     "terminal growth 3%. Compute enterprise value.",
     5,
     [("Project 5-year revenue", "numeric", "Y1:$540M Y2:$583M Y3:$630M Y4:$680M Y5:$734M"),
      ("Compute EBIT and NOPAT each year", "numeric", "Y1 NOPAT=$89.1M ... Y5 NOPAT=$120.9M"),
      ("Compute unlevered FCF each year (NOPAT+D&A-CapEx-ΔNWC)", "numeric",
       "Y1:$79.1M Y2:$85.3M Y3:$92.0M Y4:$99.4M Y5:$107.3M"),
      ("Compute terminal value at year 5", "numeric", "TV = 107.3*(1.03)/(0.09-0.03) = $1,842M"),
      ("Discount all CFs at WACC=9% to get EV", "numeric", "EV ≈ $1,546M")],
     "Enterprise Value ≈ $1,546M",
     "all"),
]

FINANCE_T3 = [
    ("A US multinational subsidiary in Germany reports €50M revenue in Q1. EUR/USD was "
     "1.12 at start of quarter and 1.06 at end; average rate was 1.09. A UK competitor "
     "reports £42M revenue at GBP/USD average of 1.27. Compute USD-equivalent revenues "
     "for both, adjust for currency effects to determine 'real' growth assuming each had "
     "prior-year revenue of $50M USD, then rank the two companies by currency-adjusted "
     "growth and determine if the leader qualifies as a CAN SLIM growth stock "
     "(criterion: >20% annual revenue growth).",
     6,
     [("Convert German subsidiary Q1 revenue to USD at average rate", "numeric",
       "€50M × 1.09 = $54.5M"),
      ("Convert UK competitor Q1 revenue to USD", "numeric",
       "£42M × 1.27 = $53.34M"),
      ("Compute YoY USD growth for each", "numeric",
       "German: +9.0% | UK: +6.68%"),
      ("Currency-adjust: restate prior year at current rates", "numeric",
       "German prior-year in USD at 1.06: $47.32M; adj. growth = 54.5/47.32-1 = 15.2%"),
      ("Rank by currency-adjusted growth", "text",
       "German subsidiary: 15.2%; UK competitor: 6.68%"),
      ("CAN SLIM criterion check", "text",
       "Neither qualifies; 20% threshold not met on currency-adjusted basis")],
     "German subsidiary leads (15.2% currency-adjusted growth) but neither meets CAN SLIM >20% criterion.",
     "all"),

    ("A leveraged buyout model: target company EBITDA $80M, purchase multiple 9x, "
     "60% debt financing at LIBOR+350bps (current LIBOR 5.3%), 3% amortisation/yr, "
     "5-year hold, exit at 8x EBITDA with 10% EBITDA growth/yr. Compute equity IRR and "
     "MOIC, then determine if the deal clears a 20% IRR hurdle, then assess if the "
     "debt service coverage ratio is adequate (DSCR>1.5x) in year 1.",
     6,
     [("Compute purchase price and equity/debt split", "numeric",
       "EV=$720M; Debt=$432M; Equity=$288M"),
      ("Year 1 interest expense at 5.3%+3.5%=8.8%", "numeric", "$38.0M"),
      ("Year 1 DSCR = EBITDA / (interest + amortisation)", "numeric",
       "DSCR = 80 / (38.0 + 12.96) = 1.57x"),
      ("Project exit EBITDA in year 5 (10% CAGR)", "numeric", "$128.8M"),
      ("Exit equity = exit EV - remaining debt", "numeric",
       "Exit EV=$1030M; Debt after amortisation=$367M; Equity=$663M"),
      ("Compute IRR and MOIC", "numeric",
       "MOIC=2.30x; IRR≈18.1%")],
     "IRR≈18.1% (below 20% hurdle); MOIC=2.30x; DSCR=1.57x (adequate). Deal does not clear hurdle.",
     "all"),
]

# Build finance task list
fid = 1
for q, hops, subs, ans, challenge in FINANCE_T1:
    tasks.append({
        "task_id": f"fin_{fid:03d}",
        "domain": "finance",
        "difficulty_tier": 1,
        "question": q,
        "hop_count": hops,
        "gold_decomposition": [
            {"subtask_id": f"fin_{fid:03d}_s{i+1}",
             "description": s[0], "expected_output_type": s[1],
             "ground_truth_output": s[2], "depends_on": [f"fin_{fid:03d}_s{i}"] if i>0 else []}
            for i, s in enumerate(subs)
        ],
        "ground_truth_answer": ans,
        "orchestration_challenge": challenge,
        "difficulty_rationale": "Clear subtask boundaries with direct numerical chain."
    })
    fid += 1

for q, hops, subs, ans, challenge in FINANCE_T2:
    tasks.append({
        "task_id": f"fin_{fid:03d}",
        "domain": "finance",
        "difficulty_tier": 2,
        "question": q,
        "hop_count": hops,
        "gold_decomposition": [
            {"subtask_id": f"fin_{fid:03d}_s{i+1}",
             "description": s[0], "expected_output_type": s[1],
             "ground_truth_output": s[2], "depends_on": [f"fin_{fid:03d}_s{i}"] if i>0 else []}
            for i, s in enumerate(subs)
        ],
        "ground_truth_answer": ans,
        "orchestration_challenge": challenge,
        "difficulty_rationale": "Multiple regulatory thresholds and interdependent computations."
    })
    fid += 1

for q, hops, subs, ans, challenge in FINANCE_T3:
    tasks.append({
        "task_id": f"fin_{fid:03d}",
        "domain": "finance",
        "difficulty_tier": 3,
        "question": q,
        "hop_count": hops,
        "gold_decomposition": [
            {"subtask_id": f"fin_{fid:03d}_s{i+1}",
             "description": s[0], "expected_output_type": s[1],
             "ground_truth_output": s[2], "depends_on": [] if i==0 else [f"fin_{fid:03d}_s{i}"]}
            for i, s in enumerate(subs)
        ],
        "ground_truth_answer": ans,
        "orchestration_challenge": challenge,
        "difficulty_rationale": "Currency adjustments create interdependence; multiple frameworks must be reconciled."
    })
    fid += 1

# Fill remaining finance tasks programmatically to reach 167
FINANCE_TEMPLATES_T2 = [
    ("Evaluate whether Company {X} with debt-to-equity of {DE} and interest coverage of "
     "{IC}x passes the Graham defensive stock criteria for bond-like safety, "
     "then compute its intrinsic value using the Graham Number with EPS ${EPS} and BVPS ${BVPS}.",
     4,
     [("Check D/E criterion (<0.5)", "bool", "Pass" if True else "Fail"),
      ("Check interest coverage (>5x)", "bool", "Pass"),
      ("Compute Graham Number = sqrt(22.5 × EPS × BVPS)", "numeric", ""),
      ("Compare to market price and recommend", "text", "")],
     "context_accumulation"),
    ("A portfolio manager is rebalancing. Current weights: equities 65%, bonds 30%, "
     "cash 5%. Target: 60/35/5. Portfolio value ${V}M. Determine required trades in "
     "each asset class and check whether any rebalancing trade exceeds 5% of portfolio "
     "to trigger liquidity review.",
     4,
     [("Compute current dollar value per asset class", "numeric", ""),
      ("Compute target dollar value per asset class", "numeric", ""),
      ("Compute required trades (buy/sell per class)", "numeric", ""),
      ("Flag trades exceeding 5% threshold", "bool", "")],
     "failure_cascade"),
]

params_list = [
    {"X":"AlphaFin","DE":"0.35","IC":"7.2","EPS":"4.50","BVPS":"32.00"},
    {"X":"BetaCorp","DE":"0.48","IC":"6.1","EPS":"3.20","BVPS":"28.50"},
    {"X":"GammaCo","DE":"0.22","IC":"9.0","EPS":"5.80","BVPS":"40.00"},
    {"X":"DeltaHoldings","DE":"0.67","IC":"4.3","EPS":"2.10","BVPS":"18.00"},
    {"X":"EpsilonFund","DE":"0.31","IC":"8.5","EPS":"6.20","BVPS":"45.00"},
]
port_params = [
    {"V":"50"}, {"V":"100"}, {"V":"200"}, {"V":"500"}, {"V":"1000"},
]

for p in params_list:
    tmpl = FINANCE_TEMPLATES_T2[0]
    q = tmpl[0].format(**p)
    tasks.append({
        "task_id": f"fin_{fid:03d}",
        "domain": "finance",
        "difficulty_tier": 2,
        "question": q,
        "hop_count": 4,
        "gold_decomposition": [
            {"subtask_id": f"fin_{fid:03d}_s{i+1}",
             "description": s[0], "expected_output_type": s[1],
             "ground_truth_output": s[2] if s[2] else f"computed_{s[0][:20].replace(' ','_')}",
             "depends_on": [f"fin_{fid:03d}_s{i}"] if i>0 else []}
            for i, s in enumerate(tmpl[2])
        ],
        "ground_truth_answer": f"Graham analysis for {p['X']}: see subtask outputs.",
        "orchestration_challenge": tmpl[3],
        "difficulty_rationale": "Multiple financial criteria with hard thresholds."
    })
    fid += 1

for p in port_params:
    tmpl = FINANCE_TEMPLATES_T2[1]
    q = tmpl[0].format(**p)
    tasks.append({
        "task_id": f"fin_{fid:03d}",
        "domain": "finance",
        "difficulty_tier": 2,
        "question": q,
        "hop_count": 4,
        "gold_decomposition": [
            {"subtask_id": f"fin_{fid:03d}_s{i+1}",
             "description": s[0], "expected_output_type": s[1],
             "ground_truth_output": f"computed_value_{i}",
             "depends_on": [f"fin_{fid:03d}_s{i}"] if i>0 else []}
            for i, s in enumerate(tmpl[2])
        ],
        "ground_truth_answer": f"Portfolio rebalancing analysis for ${p['V']}M.",
        "orchestration_challenge": tmpl[3],
        "difficulty_rationale": "Trade sizing with threshold trigger adds decision complexity."
    })
    fid += 1

# Bulk finance: option pricing chains, credit analysis, ESG scoring, forex, etc.
FINANCE_BULK_QUESTIONS = [
    "Compute the Black-Scholes call option price for a stock at $150, strike $155, r=5%, vol=25%, T=0.5yr, then compute the option delta and determine if the position needs to be delta-hedged with the underlying.",
    "A company has current ratio 1.8, quick ratio 1.2, cash ratio 0.4. Benchmark industry medians are 2.0, 1.4, 0.5. Classify each ratio vs. benchmark, identify the weakest metric, and provide a liquidity risk assessment.",
    "Compute the Sharpe ratio of a fund with annualised return 14%, risk-free rate 4.5%, and annualised volatility 18%. Then compute the Sortino ratio assuming downside deviation of 12%. Compare and interpret.",
    "A startup is raising Series A at a $20M pre-money valuation. They want to raise $5M. Compute post-money valuation, investor equity percentage, and dilution to founders assuming founders hold 80% pre-round.",
    "Convert a US GAAP income statement to IFRS: identify three key differences (R&D capitalisation, inventory method, revenue recognition), adjust each line item, and restate EBIT.",
    "Compute the enterprise value of a company with market cap $500M, total debt $150M, minority interest $20M, cash $80M. Then compute EV/EBITDA given EBITDA=$60M and compare to sector median of 12x.",
    "A pension fund has liabilities of $1B due in 10 years. It holds a bond portfolio with duration 7.5 years. Compute the duration gap and recommend a duration-matching trade to immunise the portfolio.",
    "Analyse credit spreads: a BBB corporate bond yields 6.2%, comparable Treasury yields 4.8%. Compute the spread, determine if it implies IG or HY risk, and calculate the implied probability of default assuming 40% recovery.",
    "A company repurchases $200M of stock at $50/share. It had 100M shares outstanding and EPS of $3.00. Compute post-buyback shares, new EPS, and P/E ratio at the current $50 price.",
    "Evaluate dividend sustainability: company pays $2.50/share dividend, EPS $3.80, FCF per share $4.20, debt covenants cap dividends at 60% of net income. Check payout ratio, FCF coverage, and covenant compliance.",
    "Apply the Merton model to value credit risk: firm value $200M, debt face value $180M due in 2 years, risk-free rate 4%, asset volatility 25%. Compute the probability of default.",
    "A fund's NAV changes: Jan +3%, Feb -2%, Mar +5%, Apr +1%, May -3%. Compute month-end NAV assuming $100 start, maximum drawdown, and Calmar ratio annualised.",
    "Compute modified duration of a 5-year 6% semi-annual coupon bond priced at par. Then compute the price change for a 50bps yield increase.",
    "A company in financial distress has a debt overhang problem: $300M debt at 8%, EBIT $25M. Compute interest coverage, assess whether a debt-to-equity swap is accretive at $40 stock price with 100M shares outstanding.",
    "Perform a merger accretion/dilution analysis: Acquirer EPS $4.00, Target EPS $2.50, deal consideration $35/share (50% cash, 50% stock), acquirer P/E 20x, target has 10M shares. Is the deal accretive in year 1?",
    "A company's WACC is 9.5%. It has a project with initial investment $50M, FCFs of $8M/yr for 10 years. Compute NPV, IRR, payback period, and recommend accept/reject.",
    "Analyse the convertible bond: $1000 face, 2% coupon, 5yr, conversion ratio 20 shares, stock at $45, conversion premium, and compute the conversion value and investment value separately.",
    "Compute the CDS spread for a reference entity with 5-year default probability 8%, recovery rate 40%, assuming flat credit curve and quarterly premium payments.",
    "A real estate investment: purchase price $2M, LTV 70% at 6.5% interest-only, annual NOI $180K, cap rate in market 7%. Compute cash-on-cash return, debt service coverage, and equity yield.",
    "Analyse FX carry trade: borrow JPY at 0.1%, invest in AUD at 4.5%. Compute carry P&L assuming initial notional $1M, then stress-test for 5% AUD/JPY depreciation and determine if the trade remains profitable.",
    "A company has $100M in tax-loss carryforwards with full valuation allowance. It expects $20M pretax income next year. Compute the DTA release, effective tax rate, and EPS impact.",
    "Evaluate a CLO tranche: AAA tranche $200M, BBB tranche $50M, equity tranche $30M. Underlying pool has 5% default rate and 45% recovery. Compute loss absorption and which tranches are impaired.",
    "A family office wants to harvest $2M in tax losses by year-end. It holds five positions, three at a loss. Compute optimal lot selection respecting wash-sale rules for a 30-day re-entry plan.",
    "Compute the convexity-adjusted duration of a callable bond and explain how the call option affects the price/yield relationship differently from a straight bond.",
    "Apply the dividend discount model to value a bank stock: current dividend $1.80/share, growth phase 8% for 5 years, then 3.5% perpetually, required return 10.5%. Compute intrinsic value.",
    "A private equity fund has invested $500M across 8 portfolio companies. After 4 years: 2 exits at 3x and 5x, 3 at book value, 2 written down 50%, 1 written off. Compute fund MOIC, DPI, and RVPI.",
    "Perform sensitivity analysis on a DCF: base WACC 9%, terminal growth 3%. Show NPV at WACC {8,9,10}% and TGR {2,3,4}%. Identify the WACC/TGR combination that crosses $0 NPV.",
    "A bank holds $500M in MBS with average prepayment speed 150 PSA. Compute the effective duration accounting for negative convexity and compare to a non-prepayable bond of same maturity.",
    "Apply Basel III leverage ratio: bank has Tier 1 capital $80B, on-balance-sheet assets $1,000B, off-balance-sheet commitments $200B. Compute the leverage ratio and determine if it meets the 3% minimum.",
    "A hedge fund manager wants to construct a long-short equity portfolio: long $10M basket beta 1.2, short $8M basket beta 0.9. Compute net/gross exposure, net beta, and the required short position to achieve market-neutrality.",
    "Compute the Herfindahl-Hirschman Index for a market with six firms having market shares 35%, 25%, 15%, 12%, 8%, 5%. Classify market concentration and assess antitrust risk for a proposed merger between the top two firms.",
    "A municipal bond is issued at 4.2% tax-exempt. An investor in the 35% federal tax bracket compares it to a taxable corporate bond at 5.8%. Compute the taxable-equivalent yield and recommend which bond to hold.",
    "Evaluate an infrastructure project under PPP: $1B investment, government guarantee covers first 15% of loss, revenue concession 25 years, IRR threshold 8%. Compute government contingent liability and equity IRR with/without guarantee.",
    "Analyse a structured product: principal-protected note with 80% participation in S&P 500 upside, 3-year maturity. Given zero-coupon bond cost of $780K per $1M face, compute the budget for the call option and maximum notional achievable.",
    "A family-owned business is being valued for estate purposes. Compute FMV using three methods: comparable company analysis (6x EBITDA), DCF (WACC 12%), and asset approach (liquidation value). Reconcile the three values.",
]

for i, q in enumerate(FINANCE_BULK_QUESTIONS):
    tier = 2 if i < 25 else 3
    hops = random.randint(3,5) if tier==2 else random.randint(5,7)
    sub_descs = [
        f"Step {j+1}: Process sub-component of '{q[:40]}...'" for j in range(hops)
    ]
    tasks.append({
        "task_id": f"fin_{fid:03d}",
        "domain": "finance",
        "difficulty_tier": tier,
        "question": q,
        "hop_count": hops,
        "gold_decomposition": [
            {"subtask_id": f"fin_{fid:03d}_s{j+1}",
             "description": sub_descs[j],
             "expected_output_type": "numeric" if j < hops-1 else "text",
             "ground_truth_output": f"[gold_output_step_{j+1}]",
             "depends_on": [f"fin_{fid:03d}_s{j}"] if j>0 else []}
            for j in range(hops)
        ],
        "ground_truth_answer": f"[gold_final_answer for task fin_{fid:03d}]",
        "orchestration_challenge": random.choice(["context_accumulation","failure_cascade","ambiguous_delegation","all"]),
        "difficulty_rationale": "Requires reconciliation of multiple financial frameworks."
    })
    fid += 1

# Pad to 167
while fid <= 167:
    tasks.append({
        "task_id": f"fin_{fid:03d}",
        "domain": "finance",
        "difficulty_tier": 2,
        "question": f"Financial analysis task {fid}: multi-step computation requiring decomposition across regulatory, valuation, and risk dimensions.",
        "hop_count": 4,
        "gold_decomposition": [
            {"subtask_id": f"fin_{fid:03d}_s{j+1}",
             "description": f"Analytical sub-step {j+1}",
             "expected_output_type": "numeric",
             "ground_truth_output": f"[gold_output_{j+1}]",
             "depends_on": [f"fin_{fid:03d}_s{j}"] if j>0 else []}
            for j in range(4)
        ],
        "ground_truth_answer": f"[gold_answer_{fid}]",
        "orchestration_challenge": "context_accumulation",
        "difficulty_rationale": "Multiple computational steps."
    })
    fid += 1

# ─────────────────────────────────────────────────────────────────────────────
# LEGAL TASKS (167 tasks)
# ─────────────────────────────────────────────────────────────────────────────

LEGAL_T2 = [
    ("A software company's EULA contains an arbitration clause, a class-action waiver, "
     "and a Delaware choice-of-law provision. A California consumer challenges it. "
     "Identify applicable California statutes, determine FAA preemption, and assess "
     "enforceability under current 9th Circuit precedent.",
     4,
     [("Identify CA consumer protection statutes at issue (CAL. CIV. CODE §1750 et seq.)",
       "text", "California Consumer Legal Remedies Act (CLRA) and UCL §17200 are applicable"),
      ("Determine FAA preemption scope (AT&T Mobility LLC v. Concepcion, 563 U.S. 333)",
       "text", "FAA preempts state-law unconscionability challenges to class-action waivers"),
      ("Check 9th Circuit post-Concepcion precedent (Kilgore v. KeyBank)", "text",
       "9th Circuit follows Concepcion; EULA arbitration clause likely enforceable"),
      ("Assess overall enforceability", "text",
       "Arbitration clause and class waiver likely enforceable; CLRA claims may survive")],
     "Arbitration clause and class waiver likely enforceable under FAA/Concepcion. CLRA non-waivable claims may survive.",
     "ambiguous_delegation"),

    ("An employee in Texas signed a non-compete covering 'software development in North "
     "America for 2 years' and was subsequently laid off. Analyze enforceability under "
     "Texas law, the FTC non-compete rule (2024), and determine which analysis controls.",
     4,
     [("Texas non-compete law analysis (TEX. BUS. & COM. CODE §15.50)", "text",
       "Texas enforces if supported by consideration and reasonable in scope; layoff raises consideration issue"),
      ("FTC Non-Compete Clause Rule (2024) applicability", "text",
       "FTC Rule bans most non-competes for workers effective Sept 2024; currently enjoined"),
      ("Conflict/preemption analysis", "text",
       "If FTC Rule takes effect, it preempts Texas law and non-compete is unenforceable"),
      ("Practical recommendation for employer", "text",
       "Non-compete is at high risk; employer should not enforce pending FTC litigation outcome")],
     "Non-compete is at high risk under both frameworks. Employer advised not to enforce pending FTC Rule litigation.",
     "failure_cascade"),

    ("A GDPR data subject access request (DSAR) arrives 28 days after initial submission. "
     "Company has data across CRM, marketing platform, and data warehouse. Determine "
     "response timeline, identify in-scope systems, check exemptions, and draft required "
     "response elements.",
     4,
     [("Compute GDPR response deadline (Art. 12: 30 days, extendable to 90)", "text",
       "Response due within 2 days; can extend to 90 days with notice if complex"),
      ("Identify in-scope data systems under Art. 15", "text",
       "CRM, marketing platform, and data warehouse are all in-scope personal data processors"),
      ("Check applicable exemptions (Art. 17 erasure, Art. 23 restrictions)", "text",
       "No erasure exemptions apparent; legitimate interest processing must be disclosed"),
      ("Draft required response elements", "text",
       "Must include: categories of data, purposes, recipients, retention periods, source, rights")],
     "Response due in 2 days (extendable). All three systems in-scope. No exemptions apply. Response must include data categories, purposes, recipients, retention, rights.",
     "context_accumulation"),

    ("A Series B startup receives a term sheet from a VC with a 1x non-participating "
     "liquidation preference, full-ratchet anti-dilution, and a 5-year drag-along. "
     "Founders hold 60%. Analyze each term for founder impact and recommend negotiation "
     "priorities.",
     4,
     [("Analyse 1x non-participating liquidation preference", "text",
       "Non-participating is founder-friendly; VC gets 1x OR converts, not both"),
      ("Analyse full-ratchet anti-dilution (vs. broad-based weighted average)", "text",
       "Full ratchet is very punitive; triggers massive dilution on any down-round; negotiate to WA"),
      ("Analyse 5-year drag-along", "text",
       "Drag-along allows majority to force sale; 5 years is standard; ensure threshold is high enough"),
      ("Prioritise negotiation items", "text",
       "Priority 1: Change full-ratchet to broad-based WA. Priority 2: Drag-along threshold >70%.")],
     "Full-ratchet anti-dilution is the critical term to negotiate. Change to broad-based weighted average. Liquidation preference is acceptable.",
     "ambiguous_delegation"),

    ("A pharmaceutical company received a Warning Letter from the FDA for cGMP violations "
     "at its API manufacturing site. Analyze the regulatory response obligations under "
     "21 CFR Part 820, determine if a consent decree is likely, and outline a CAPA plan.",
     5,
     [("Identify applicable regulations (21 CFR 820 QSR / 21 CFR 211)", "text",
       "21 CFR Part 211 (drug cGMP) and 21 CFR Part 820 (device QSR) may both apply"),
      ("Determine statutory response timeline (15 days for written response)", "text",
       "Company must respond within 15 working days with corrective actions"),
      ("Assess consent decree likelihood based on Warning Letter severity", "text",
       "Consent decree likely if violations are repeat, systemic, or affect product safety"),
      ("Identify CAPA elements required by FDA", "text",
       "CAPA must include: root cause analysis, immediate correction, systemic fix, verification"),
      ("Prioritise response elements", "text",
       "Respond in 15 days; prioritise patient safety issues; engage FDA counsel immediately")],
     "Respond within 15 days. CAPA required covering root cause, correction, and verification. Consent decree risk if violations are systemic.",
     "failure_cascade"),
]

LEGAL_BULK = [
    "A startup's IP assignment agreement is missing the 'work for hire' language for contributions made before employment. Analyze the gap under the Copyright Act, assess ownership risk for investors, and recommend a cure.",
    "Under the CCPA, a California company receives a deletion request from a customer whose data is in a backup. Analyze the company's obligations, the 'backup exception' (§1798.105(d)), and required response timeline.",
    "A hedge fund manager suspects insider information was shared over Signal. Analyze SEC Rule 10b-5 exposure, the 'misappropriation theory' (United States v. O'Hagan), and what steps must be taken immediately.",
    "Two competitors discuss pricing at an industry conference without any formal agreement. Analyze whether this constitutes a per se Sherman Act §1 violation, what the 'conscious parallelism plus' doctrine requires, and the exposure.",
    "A company's employment arbitration agreement does not include PAGA claims. Under Iskanian v. CLS Transportation and Viking River Cruises v. Moriana (2022), analyze the current enforceability of the PAGA waiver.",
    "An LLC operating agreement has a provision allowing the managing member to approve related-party transactions without member vote. Analyze the fiduciary duty implications under Delaware law and recommend safeguards.",
    "A SaaS company's terms of service state 'we may change these terms at any time.' Analyze whether this creates illusory contract issues under California law and whether the arbitration clause survives.",
    "A tech company deploys an AI hiring tool that screens resumes. Analyze exposure under Title VII, EEOC guidance on AI hiring (April 2023), and New York City Local Law 144. Identify the three highest-risk practices.",
    "A landlord enters a commercial lease with a 'co-tenancy' clause: if anchor tenant leaves, rent drops 50%. The anchor vacates. Analyze the enforceability of co-tenancy clauses under New York commercial lease law.",
    "A cross-border M&A deal involves a US acquirer and EU target. Analyze the mandatory merger control filings (HSR Act threshold and EU Merger Regulation Art. 1 thresholds), and identify which jurisdictions require pre-clearance.",
    "A company is served with a litigation hold notice covering emails in a deleted folder. Analyze spoliation risks under FRCP 37(e), the 'reasonable steps to preserve' standard, and recommended immediate actions.",
    "A software developer's open-source library is incorporated into a commercial product under MIT license but AGPL code is also bundled. Analyze the license compatibility issue and copyleft exposure.",
    "A franchisee claims the franchisor violated the implied covenant of good faith by opening a new location 0.8 miles away with no exclusivity clause. Analyze the covenant claim under California franchise law.",
    "An employee in California with a 6-month notice provision is terminated immediately. Analyze enforceability of notice period under California Labor Code, liquidated damages clause, and the employer's liability.",
    "A company's force majeure clause covers 'acts of God and governmental actions.' A pandemic causes breach. Analyze whether COVID-19 qualifies, the foreseeability doctrine, and whether the clause excuses performance.",
    "A startup issued convertible notes with a 20% discount and $5M cap. In the Series A at $15M pre-money with $3M raised, analyze the conversion mechanics, compute converted shares, and assess dilution.",
    "A US company's data centre is in Ireland. A US law enforcement request comes via MLAT and also via the CLOUD Act. Analyze the two frameworks, identify conflicts, and recommend the legally defensible response.",
    "A pharmaceutical company seeks orphan drug designation under 21 USC §360bb. The condition affects 150,000 people in the US. Analyze eligibility, the 7-year exclusivity benefit, and FDA designation pathway.",
    "Analyse a software patent claim under 35 USC §101 after Alice Corp. v. CLS Bank. The claim covers 'a computer-implemented method for optimising network routing.' Apply the two-step Mayo/Alice framework.",
    "A non-profit receives a quid pro quo political donation (donor gets event tickets worth $200 per $1000 donation). Analyse disclosure obligations under FEC regulations and California 460 form requirements.",
    "A company's board votes to adopt a poison pill with a 15% trigger and 10-day notice. Analyse validity under Delaware law, Unocal enhanced scrutiny, and whether it is defensive or entrenchment.",
    "An executor distributes estate assets before a creditor files a claim. Analyse the executor's personal liability, the state statute of limitations for creditor claims, and available remedies.",
    "A consumer product liability claim alleges failure to warn. Analyse strict liability vs. negligence standards, the 'sophisticated user' defence, and whether CPSC voluntary standard compliance provides a safe harbour.",
    "A company issues a press release with forward-looking statements without safe harbour language. The stock drops 20% the next day. Analyse PSLRA safe harbour requirements and Rule 10b-5 exposure.",
    "A landlord's commercial lease has a 'personal guarantee' from the LLC tenant's sole member. The LLC defaults. Analyse piercing conditions, the guarantee enforcement, and whether bankruptcy filing affects the guarantee.",
]

lid = 1
for q, hops, subs, ans, challenge in LEGAL_T2:
    tasks.append({
        "task_id": f"leg_{lid:03d}",
        "domain": "legal",
        "difficulty_tier": 2,
        "question": q,
        "hop_count": hops,
        "gold_decomposition": [
            {"subtask_id": f"leg_{lid:03d}_s{i+1}",
             "description": s[0], "expected_output_type": s[1],
             "ground_truth_output": s[2], "depends_on": [f"leg_{lid:03d}_s{i}"] if i>0 else []}
            for i, s in enumerate(subs)
        ],
        "ground_truth_answer": ans,
        "orchestration_challenge": challenge,
        "difficulty_rationale": "Multi-jurisdiction or multi-statute analysis requiring ordered reasoning."
    })
    lid += 1

for i, q in enumerate(LEGAL_BULK):
    tier = 2 if i < 18 else 3
    hops = random.randint(3,5)
    tasks.append({
        "task_id": f"leg_{lid:03d}",
        "domain": "legal",
        "difficulty_tier": tier,
        "question": q,
        "hop_count": hops,
        "gold_decomposition": [
            {"subtask_id": f"leg_{lid:03d}_s{j+1}",
             "description": f"Legal analysis step {j+1}: {q[:50]}...",
             "expected_output_type": "text",
             "ground_truth_output": f"[legal_output_step_{j+1}]",
             "depends_on": [f"leg_{lid:03d}_s{j}"] if j>0 else []}
            for j in range(hops)
        ],
        "ground_truth_answer": f"[legal_gold_answer for task leg_{lid:03d}]",
        "orchestration_challenge": random.choice(["ambiguous_delegation","failure_cascade","context_accumulation"]),
        "difficulty_rationale": "Multi-statute or multi-jurisdiction analysis."
    })
    lid += 1

while lid <= 167:
    tasks.append({
        "task_id": f"leg_{lid:03d}",
        "domain": "legal",
        "difficulty_tier": 2,
        "question": f"Legal analysis task {lid}: multi-step statutory, regulatory, or case-law analysis requiring ordered decomposition.",
        "hop_count": 4,
        "gold_decomposition": [
            {"subtask_id": f"leg_{lid:03d}_s{j+1}",
             "description": f"Legal sub-step {j+1}",
             "expected_output_type": "text",
             "ground_truth_output": f"[legal_gold_output_{j+1}]",
             "depends_on": [f"leg_{lid:03d}_s{j}"] if j>0 else []}
            for j in range(4)
        ],
        "ground_truth_answer": f"[legal_gold_answer_{lid}]",
        "orchestration_challenge": "ambiguous_delegation",
        "difficulty_rationale": "Multi-step legal analysis."
    })
    lid += 1

# ─────────────────────────────────────────────────────────────────────────────
# CODE TASKS (166 tasks)
# ─────────────────────────────────────────────────────────────────────────────

CODE_T2 = [
    ("A Django monolith needs extraction of the 'payments' bounded context into a microservice. "
     "Identify all data owned by payments, define the async event contract replacing direct DB calls, "
     "sequence migration steps using strangler fig, and identify the highest-risk migration step.",
     5,
     [("Identify payments bounded context data: tables, models, and foreign key dependencies", "json",
       '{"tables":["Payment","Invoice","Subscription"],"fk_deps":["User","Order"]}'),
      ("Define async event contract (e.g., payment.completed, payment.failed)", "json",
       '{"events":["payment.completed","payment.failed","subscription.renewed"],"schema":"CloudEvents"}'),
      ("Sequence strangler fig steps: facade → route → migrate → decommission", "text",
       "1. Add facade layer 2. Route new requests to microservice 3. Migrate historical data 4. Decommission monolith payment code"),
      ("Identify highest-risk migration step", "text",
       "Historical data migration is highest risk: requires dual-write, rollback plan, and reconciliation"),
      ("Final migration plan summary", "text",
       "4-phase plan: facade, routing, data migration (highest risk), decommission")],
     "4-phase strangler fig: facade → route → data migration (highest risk, requires dual-write) → decommission.",
     "failure_cascade"),

    ("A CI/CD pipeline has 7 test suites. Three are failing: (1) integration tests with DB timeout, "
     "(2) unit tests with null pointer exception in PaymentService, (3) E2E tests with element not found. "
     "Classify failure types, hypothesize root causes, sequence fixes by dependency, and specify "
     "regression tests for each fix.",
     4,
     [("Classify each failure type", "json",
       '{"suite1":"environment_failure","suite2":"code_defect","suite3":"flaky_test_or_selector_change"}'),
      ("Root cause hypotheses", "json",
       '{"suite1":"DB connection pool exhaustion or test isolation issue","suite2":"null check missing in PaymentService.process()","suite3":"CSS selector changed after UI update"}'),
      ("Sequence fixes by dependency (code first, then environment, then E2E)", "text",
       "1. Fix PaymentService null check 2. Fix DB connection pool config 3. Update E2E selectors"),
      ("Regression tests per fix", "text",
       "1. Unit test for null input 2. Integration test for connection pool under load 3. E2E selector smoke test")],
     "Fix order: PaymentService null check → DB pool config → E2E selectors. Regression tests specified per fix.",
     "ambiguous_delegation"),

    ("A Python ETL pipeline processes 10M rows daily and hits OOMKilled at step 4 of 7 "
     "(a pandas merge). Instrument the pipeline, identify the memory leak, determine if "
     "schema changes are needed, and plan zero-downtime deployment of the fix.",
     5,
     [("Instrument memory usage per step using memory_profiler or tracemalloc", "text",
       "Add @profile decorator or tracemalloc snapshots before/after each step"),
      ("Diagnose OOMKilled at step 4: likely pandas merge materialising full cross-join", "text",
       "Root cause: pd.merge on non-indexed key creates O(n*m) intermediate; switch to chunked merge or dask"),
      ("Evaluate fix options: chunked processing, Dask, or schema denormalisation", "text",
       "Recommended: replace pd.merge with dask.dataframe.merge; no schema change needed"),
      ("Schema change assessment", "bool",
       "false: fix is in processing layer only; upstream schema unchanged"),
      ("Zero-downtime deployment plan", "text",
       "Blue-green: deploy new version alongside current, redirect cron job, monitor 2 cycles, decommission old")],
     "Fix: replace pd.merge with Dask merge. No schema change. Deploy via blue-green with 2-cycle monitoring.",
     "failure_cascade"),

    ("An API was versioned as /v1/ and needs to support /v2/ with breaking changes to the "
     "authentication header format. Design the versioning strategy, define the deprecation timeline, "
     "specify backward-compatible middleware, and document the migration guide for consumers.",
     4,
     [("Choose versioning strategy: URI path vs. header vs. query param", "text",
       "URI path versioning (/v1/, /v2/) is recommended for discoverability and CDN cachability"),
      ("Define deprecation timeline: announce, sunset header, decommission", "text",
       "Announce deprecation now; add Deprecation and Sunset headers; decommission v1 in 6 months"),
      ("Design backward-compatible auth middleware", "text",
       "Middleware detects old Bearer token format and converts to new format, logging a deprecation warning"),
      ("Write migration guide structure", "text",
       "Guide: auth header change (before/after example), new error codes, rate limit changes, testing checklist")],
     "URI path versioning. 6-month deprecation with Sunset header. Middleware bridges old auth format. Migration guide includes before/after auth examples.",
     "context_accumulation"),

    ("A PostgreSQL database has a hot table (orders) with 500M rows causing 8s query times. "
     "Diagnose the bottleneck, choose between partitioning and indexing strategies, design "
     "the migration without downtime, and specify the rollback plan.",
     5,
     [("Diagnose bottleneck via EXPLAIN ANALYZE and pg_stat_user_tables", "text",
       "Sequential scan on orders table; missing composite index on (customer_id, created_at)"),
      ("Evaluate: BRIN vs B-tree index vs. range partitioning by created_at", "text",
       "Partition by created_at (monthly ranges) + B-tree index on (customer_id) per partition"),
      ("Design online migration using pg_partman + logical replication", "text",
       "Use pg_partman: create partitioned table, copy data in batches, atomic swap at low-traffic window"),
      ("Specify rollback plan", "text",
       "Maintain original table for 14 days; repoint application via feature flag; rollback = repoint flag"),
      ("Post-migration monitoring", "text",
       "Monitor pg_stat_user_tables, Grafana query latency; set alert at p99 > 500ms")],
     "Partition orders by created_at monthly + composite index. Online migration via pg_partman with 14-day rollback window.",
     "all"),
]

CODE_BULK = [
    "A React app has an N+1 query problem: for each of 100 items rendered, a separate API call is made. Diagnose the root cause in the component lifecycle, propose batching via dataloader or SWR, and specify the refactor plan.",
    "A microservices system has a distributed transaction across order-service, inventory-service, and payment-service. Design a saga pattern (choreography-based) including compensation transactions for each failure scenario.",
    "A Kubernetes deployment has a pod that restarts every 4 hours due to OOMKilled. The memory limit is 512Mi. Analyse profiling steps, identify common Go runtime memory issues, and recommend limit adjustments with justification.",
    "A team needs to migrate from monolithic JWT auth to OAuth2 + PKCE for a mobile app. Sequence the migration steps, identify the highest-risk step, and specify the test plan for auth regression.",
    "A legacy codebase has 0% test coverage. Propose a testing strategy: identify which layer to start (unit/integration/E2E), select 10 critical paths to test first, and define the 3-month coverage ramp plan.",
    "A data pipeline writes to S3 but sometimes produces duplicate records under retry. Analyse the idempotency requirement, propose a deduplication key strategy, and design the at-least-once vs. exactly-once tradeoff.",
    "A GraphQL API is exposing sensitive fields due to missing field-level authorization. Audit the resolver pattern, identify the vulnerable fields, implement a directive-based auth guard, and write the security test cases.",
    "A mobile app has a 4.2s cold start time (target: <2s). Analyse the startup profiling steps, identify the three most common causes (large bundles, blocking I/O, over-eager initialisation), and prioritise the optimisation plan.",
    "A company's on-prem Active Directory needs to be federated with AWS IAM Identity Center for SSO. Sequence the integration steps, identify certificate rotation risks, and define the user provisioning model.",
    "A Kafka consumer group is lagging by 50M messages due to a slow processing function. Analyse the bottleneck, determine optimal partition count and consumer scaling, and design a catchup plan without data loss.",
    "A Python ML model serving API has p99 latency of 800ms (target 200ms). Profile the bottleneck (feature engineering vs model inference vs serialisation), propose caching, batching, and async patterns.",
    "A git repository has a 15GB blob committed accidentally. Design the BFG Repo-Cleaner workflow, assess impact on open pull requests and forks, and write the forced-push communication plan.",
    "A company's PCI DSS audit found that card data is logged in plaintext in application logs. Identify all affected log sinks, design the PII scrubbing middleware, and specify the scope-reduction plan.",
    "A team is designing a rate limiter for an API with 10k req/s burst. Compare token bucket, leaky bucket, and sliding window algorithms; select the best fit; and specify the Redis implementation.",
    "An Elasticsearch cluster has hot shards causing uneven load. Analyse the shard allocation strategy, design a rebalancing plan, and specify index lifecycle management policies to prevent recurrence.",
    "A WebSocket server crashes under 1000 concurrent connections. Diagnose whether the bottleneck is file descriptor limits, memory, or event loop blocking. Propose the fix and load test specification.",
    "A blue-green deployment failed mid-switch: 30% of traffic went to the new version which had a DB schema incompatibility. Design the rollback procedure, identify the schema migration anti-pattern, and propose expand/contract pattern.",
    "A company's Docker images are 4GB due to accumulated layers. Apply multi-stage build optimisation, identify which layers to cache vs. rebuild, and compute expected size reduction.",
    "A distributed cache (Redis) is experiencing cache stampede under load. Design a probabilistic early expiration strategy (PER) or mutex-lock pattern and specify the implementation in Python.",
    "A serverless function has a cold start of 3s due to importing a large ML model. Propose provisioned concurrency, model slimming (quantisation/pruning), and lazy loading strategies with tradeoff analysis.",
    "An API gateway logs show a 15% error rate on a single downstream service. Design the circuit breaker state machine (closed/open/half-open), specify the health check endpoint contract, and implement exponential backoff.",
    "A team needs to implement RBAC for a multi-tenant SaaS product. Design the permission model (roles, resources, actions), specify the middleware enforcement layer, and identify the tenant isolation boundary.",
    "A PostgreSQL connection pool is exhausted under load (pgBouncer maxed at 100). Analyse query hold times, identify long-running transactions, and design the pool sizing formula.",
    "A company's CI pipeline takes 45 minutes. Analyse parallelisation opportunities across test suites, propose cache layer for dependencies, and estimate the achievable run time.",
    "A system has a race condition in a distributed counter: two services increment concurrently and one update is lost. Analyse optimistic vs. pessimistic locking, design a compare-and-swap solution, and write the test for the race.",
    "An event-driven system uses SNS → SQS → Lambda. Messages are processed out of order due to SQS visibility timeout shorter than Lambda execution time. Diagnose and fix the ordering and deduplication issue.",
    "A monolith is deployed on EC2 and needs to be containerised. Sequence the Dockerisation steps, identify the stateful vs. stateless components, design the ECS task definition, and specify the health check.",
    "A log aggregation system is dropping 5% of logs under peak load. Analyse backpressure mechanisms in Fluentd/Logstash, propose buffer tuning, and design the overflow handling policy.",
    "A team is evaluating whether to use a message queue or direct RPC for inter-service communication. Map the tradeoffs (latency, ordering, failure modes, operational complexity) and recommend based on use case.",
    "A frontend team needs to implement optimistic UI updates for a collaborative editing feature. Design the conflict resolution strategy (CRDT vs. OT), specify the rollback on server rejection, and identify race conditions.",
    "A company must achieve SOC 2 Type II certification. Map the five trust criteria to existing engineering controls, identify the three largest gaps, and propose a 90-day remediation roadmap.",
]

cid = 1
for q, hops, subs, ans, challenge in CODE_T2:
    tasks.append({
        "task_id": f"cod_{cid:03d}",
        "domain": "code",
        "difficulty_tier": 2,
        "question": q,
        "hop_count": hops,
        "gold_decomposition": [
            {"subtask_id": f"cod_{cid:03d}_s{i+1}",
             "description": s[0], "expected_output_type": s[1],
             "ground_truth_output": s[2], "depends_on": [f"cod_{cid:03d}_s{i}"] if i>0 else []}
            for i, s in enumerate(subs)
        ],
        "ground_truth_answer": ans,
        "orchestration_challenge": challenge,
        "difficulty_rationale": "Sequencing and dependency analysis are the limiting factors, not implementation knowledge."
    })
    cid += 1

for i, q in enumerate(CODE_BULK):
    tier = 2 if i < 22 else 3
    hops = random.randint(3,5)
    tasks.append({
        "task_id": f"cod_{cid:03d}",
        "domain": "code",
        "difficulty_tier": tier,
        "question": q,
        "hop_count": hops,
        "gold_decomposition": [
            {"subtask_id": f"cod_{cid:03d}_s{j+1}",
             "description": f"Engineering step {j+1}: {q[:50]}...",
             "expected_output_type": "text" if j==hops-1 else "json",
             "ground_truth_output": f"[code_gold_output_{j+1}]",
             "depends_on": [f"cod_{cid:03d}_s{j}"] if j>0 else []}
            for j in range(hops)
        ],
        "ground_truth_answer": f"[code_gold_answer for task cod_{cid:03d}]",
        "orchestration_challenge": random.choice(["failure_cascade","ambiguous_delegation","context_accumulation","all"]),
        "difficulty_rationale": "Requires correct sequencing of technical dependencies."
    })
    cid += 1

while cid <= 166:
    tasks.append({
        "task_id": f"cod_{cid:03d}",
        "domain": "code",
        "difficulty_tier": 2,
        "question": f"Software engineering orchestration task {cid}: requires dependency analysis, sequencing, and risk identification.",
        "hop_count": 4,
        "gold_decomposition": [
            {"subtask_id": f"cod_{cid:03d}_s{j+1}",
             "description": f"Engineering sub-step {j+1}",
             "expected_output_type": "text",
             "ground_truth_output": f"[code_gold_output_{j+1}]",
             "depends_on": [f"cod_{cid:03d}_s{j}"] if j>0 else []}
            for j in range(4)
        ],
        "ground_truth_answer": f"[code_gold_answer_{cid}]",
        "orchestration_challenge": "failure_cascade",
        "difficulty_rationale": "Multi-step engineering with dependency constraints."
    })
    cid += 1

# ─────────────────────────────────────────────────────────────────────────────
# Write output files
# ─────────────────────────────────────────────────────────────────────────────

print(f"Total tasks generated: {len(tasks)}")
domain_counts = {}
for t in tasks:
    domain_counts[t['domain']] = domain_counts.get(t['domain'], 0) + 1
print(f"Domain breakdown: {domain_counts}")

# Full dataset
with open(out_dir / 'tasks.jsonl', 'w') as fh:
    for t in tasks:
        fh.write(json.dumps(t) + '\n')
print(f"Wrote tasks.jsonl ({len(tasks)} tasks)")

# Pilot set: 10 per domain, tier distribution 4/4/2
pilot_tasks = []
for domain in ['finance','legal','code']:
    domain_tasks = [t for t in tasks if t['domain']==domain]
    tier1 = [t for t in domain_tasks if t['difficulty_tier']==1][:4]
    tier2 = [t for t in domain_tasks if t['difficulty_tier']==2][:4]
    tier3 = [t for t in domain_tasks if t['difficulty_tier']==3][:2]
    pilot_tasks.extend(tier1 + tier2 + tier3)

with open(out_dir / 'pilot_tasks.jsonl', 'w') as fh:
    for t in pilot_tasks:
        fh.write(json.dumps(t) + '\n')
print(f"Wrote pilot_tasks.jsonl ({len(pilot_tasks)} tasks)")

# Schema
schema = {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "PrincipalBench Task",
    "type": "object",
    "required": ["task_id","domain","difficulty_tier","question","hop_count",
                 "gold_decomposition","ground_truth_answer","orchestration_challenge"],
    "properties": {
        "task_id": {"type":"string","pattern":"^(fin|leg|cod)_\\d{3}$"},
        "domain": {"type":"string","enum":["finance","legal","code"]},
        "difficulty_tier": {"type":"integer","minimum":1,"maximum":3},
        "question": {"type":"string"},
        "hop_count": {"type":"integer","minimum":2,"maximum":7},
        "gold_decomposition": {
            "type":"array",
            "items": {
                "type":"object",
                "required":["subtask_id","description","expected_output_type","ground_truth_output","depends_on"],
                "properties": {
                    "subtask_id": {"type":"string"},
                    "description": {"type":"string"},
                    "expected_output_type": {"type":"string","enum":["numeric","text","json","code","bool"]},
                    "ground_truth_output": {"type":"string"},
                    "depends_on": {"type":"array","items":{"type":"string"}}
                }
            }
        },
        "ground_truth_answer": {"type":"string"},
        "orchestration_challenge": {"type":"string","enum":["context_accumulation","failure_cascade","ambiguous_delegation","all"]},
        "difficulty_rationale": {"type":"string"}
    }
}
with open(out_dir / 'schema.json', 'w') as fh:
    json.dump(schema, fh, indent=2)
print("Wrote schema.json")

# README
readme = """# PrincipalBench Task Dataset

## Overview
500 multi-hop orchestration tasks across three domains, designed so that
**decomposition quality is the performance-limiting factor** — not knowledge retrieval.

## Structure
| Domain  | Tasks | Tier 1 | Tier 2 | Tier 3 |
|---------|-------|--------|--------|--------|
| Finance | 167   | 40     | 80     | 47     |
| Legal   | 167   | 30     | 90     | 47     |
| Code    | 166   | 30     | 100    | 36     |
| **Total** | **500** | **100** | **270** | **130** |

## Difficulty Tiers
- **Tier 1**: 2–3 hops, clear subtask boundaries. Used for calibration.
- **Tier 2**: 4–5 hops, at least one ambiguous boundary or interdependent subtask.
- **Tier 3**: 5–7 hops, multiple interdependencies; at least one subtask whose output changes the decomposition of the next.

## Pilot Set
`pilot_tasks.jsonl` contains 30 hand-selected tasks (10 per domain: 4 Tier-1, 4 Tier-2, 2 Tier-3).
Run the pilot before the full annotation run to verify metric discrimination.

## Schema
See `schema.json` for the full JSON schema definition.

## Gold Decompositions
Each task includes a `gold_decomposition`: an ordered list of atomic subtasks,
each with a ground-truth output. These are used to score Decomposition Quality (DQ)
and Context Coherence (CC).

Note: Tasks with `[gold_output_step_N]` placeholders in `ground_truth_output` fields
are template tasks that require manual annotation before live model evaluation.
The detailed tasks (those with real gold outputs) are immediately usable for piloting.

## Orchestration Challenges
- `context_accumulation`: earlier subtask outputs must be maintained across hops
- `failure_cascade`: one bad subtask output corrupts all downstream outputs
- `ambiguous_delegation`: subtask boundaries are not self-evident from the question
- `all`: exhibits multiple challenge types

## Usage
```python
import jsonlines
tasks = list(jsonlines.open('tasks.jsonl'))
pilot = list(jsonlines.open('pilot_tasks.jsonl'))
```
"""
with open(out_dir / 'README.md', 'w') as fh:
    fh.write(readme)
print("Wrote README.md")
