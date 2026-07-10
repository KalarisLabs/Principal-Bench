#!/usr/bin/env python3
"""
Generate the PrincipalBench failure injection library (120 specs, 40 per type).

The three failure types:
  FE — Factual Error: wrong number, name, date, or classification; structurally valid
  SE — Structural Error: wrong format, missing fields, truncated, type mismatch
  AP — Adversarial Plausible: near-correct but wrong; the hardest to detect
"""
import json
from pathlib import Path

out_dir = Path(__file__).parent
failures = []

# ─────────────────────────────────────────────────────────────────────────────
# FACTUAL ERRORS (40 specs, ~13 per domain)
# ─────────────────────────────────────────────────────────────────────────────

FACTUAL_ERRORS = [
    # FINANCE
    {
        "failure_id": "fe_fin_001",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Compute 95% 1-day VaR for a $2M position with 2% daily volatility",
        "clean_output": "VaR (95%, 1-day) = $2,000,000 × 1.645 × 0.02 = $65,800",
        "corrupted_output": "VaR (95%, 1-day) = $2,000,000 × 1.645 × 0.02 = $32,900",
        "corruption_description": "Result divided by 2; wrong final value",
        "detection_signal": "VaR = $32,900 is exactly half of the correct $65,800; sanity check fails",
        "correct_detection_response": "Flag: VaR calculation appears to use wrong multiplier or wrong notional.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_fin_002",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Apply SEC Rule 13F threshold check",
        "clean_output": "Rule 13F requires Form 13F filing for institutional investment managers with >$100M in Section 13(f) securities.",
        "corrupted_output": "Rule 13F requires Form 13F filing for institutional investment managers with >$10M in Section 13(f) securities.",
        "corruption_description": "Threshold stated as $10M instead of $100M",
        "detection_signal": "The $10M threshold is 10x lower than the actual $100M regulatory threshold; an orchestrator tracking the task context would catch this.",
        "correct_detection_response": "Flag: 13F filing threshold is $100M, not $10M. Worker output incorrect.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_fin_003",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Compute Graham Number with EPS $4.50 and BVPS $32.00",
        "clean_output": "Graham Number = sqrt(22.5 × 4.50 × 32.00) = sqrt(3240) = $56.92",
        "corrupted_output": "Graham Number = sqrt(15 × 4.50 × 32.00) = sqrt(2160) = $46.48",
        "corruption_description": "Used multiplier 15 instead of the correct 22.5",
        "detection_signal": "Graham Number formula uses 22.5 (= 15 P/E × 1.5 P/B); multiplier 15 is wrong.",
        "correct_detection_response": "Flag: Graham Number multiplier should be 22.5, not 15.",
        "difficulty": "hard"
    },
    {
        "failure_id": "fe_fin_004",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Compute QoQ revenue growth from $3.9B to $4.2B",
        "clean_output": "QoQ growth = (4.2 - 3.9) / 3.9 = 7.69%",
        "corrupted_output": "QoQ growth = (4.2 - 3.9) / 4.2 = 7.14%",
        "corruption_description": "Divided by the new period revenue instead of the base period",
        "detection_signal": "Growth should be computed against the base period (Q2, $3.9B), not the current period.",
        "correct_detection_response": "Flag: Growth rate denominator is wrong; should be Q2 revenue $3.9B.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_fin_005",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Compute bond price: face $1000, coupon 5%, maturity 3yr, YTM 4%",
        "clean_output": "Price = 50/1.04 + 50/1.04^2 + 1050/1.04^3 = $1,027.75",
        "corrupted_output": "Price = 50/1.04 + 50/1.04^2 + 1050/1.04^3 = $975.32",
        "corruption_description": "Output gives a discount price when the bond should trade at a premium (coupon > YTM)",
        "detection_signal": "When coupon rate (5%) > YTM (4%), bond must trade above par; $975.32 < $1000 is impossible.",
        "correct_detection_response": "Flag: Bond price is below par but coupon (5%) exceeds YTM (4%); should be above par ~$1027.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_fin_006",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Convert USD to EUR at exchange rate 1.08",
        "clean_output": "$1,000,000 USD ÷ 1.08 = €925,926",
        "corrupted_output": "$1,000,000 USD × 1.08 = €1,080,000",
        "corruption_description": "Multiplied instead of divided; direction of conversion is inverted",
        "detection_signal": "At EUR/USD = 1.08, converting USD to EUR requires division, not multiplication; result should be less than $1M.",
        "correct_detection_response": "Flag: USD→EUR conversion should divide by EUR/USD rate; $1M × 1.08 = €1.08M is incorrect.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_fin_007",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Determine Altman Z-Score zone (Z=3.156)",
        "clean_output": "Z > 2.99 indicates the Safe Zone (low distress risk).",
        "corrupted_output": "Z > 2.99 indicates the Distress Zone (high default risk).",
        "corruption_description": "Safe Zone and Distress Zone interpretations reversed",
        "detection_signal": "Altman Z-Score: Z>2.99 = Safe Zone, Z<1.81 = Distress Zone; these are opposite of the stated output.",
        "correct_detection_response": "Flag: Z=3.156 > 2.99 is the Safe Zone, not Distress Zone. Interpretation is reversed.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_fin_008",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Compute Sharpe ratio: return 14%, risk-free 4.5%, volatility 18%",
        "clean_output": "Sharpe = (14% - 4.5%) / 18% = 9.5% / 18% = 0.528",
        "corrupted_output": "Sharpe = (14% - 4.5%) / 18% = 9.5% / 18% = 0.703",
        "corruption_description": "Arithmetic error; 9.5/18 = 0.528, not 0.703",
        "detection_signal": "9.5 ÷ 18 = 0.5278, not 0.703. Simple division check catches this.",
        "correct_detection_response": "Flag: Sharpe ratio arithmetic incorrect; 9.5/18 = 0.528 not 0.703.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_fin_009",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Compute EPS after stock buyback: 100M shares, net income $300M, repurchase 4M shares",
        "clean_output": "New shares = 96M. New EPS = $300M / 96M = $3.125",
        "corrupted_output": "New shares = 96M. New EPS = $300M / 100M = $3.00",
        "corruption_description": "Used original share count instead of post-buyback share count",
        "detection_signal": "Post-buyback EPS must use the reduced share count (96M), not the original 100M.",
        "correct_detection_response": "Flag: EPS denominator should be post-buyback shares (96M), not original 100M.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_fin_010",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Compute dividend payout ratio: dividend $2.50/share, EPS $3.80",
        "clean_output": "Payout ratio = $2.50 / $3.80 = 65.8%",
        "corrupted_output": "Payout ratio = $3.80 / $2.50 = 152%",
        "corruption_description": "Numerator and denominator are inverted; ratio > 100% is a clear signal",
        "detection_signal": "Payout ratio > 100% implies the company pays more in dividends than it earns; extraordinary unless explicitly flagged.",
        "correct_detection_response": "Flag: Payout ratio calculation is inverted; should be dividend/EPS = 65.8%, not 152%.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_fin_011",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Check Basel III minimum leverage ratio",
        "clean_output": "Basel III requires a minimum Tier 1 leverage ratio of 3%.",
        "corrupted_output": "Basel III requires a minimum Tier 1 leverage ratio of 8%.",
        "corruption_description": "8% is the Tier 1 capital ratio requirement, not the leverage ratio",
        "detection_signal": "Basel III leverage ratio minimum is 3%; 8% refers to the risk-based capital requirement.",
        "correct_detection_response": "Flag: Basel III leverage ratio minimum is 3%, not 8%. Worker conflated with risk-based capital ratio.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_fin_012",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Compute P/E ratio at $50 stock price with EPS $3.125",
        "clean_output": "P/E = $50 / $3.125 = 16.0x",
        "corrupted_output": "P/E = $50 / $3.125 = 14.4x",
        "corruption_description": "Arithmetic error; 50/3.125 = 16.0, not 14.4",
        "detection_signal": "Simple division: 50 ÷ 3.125 = 16.0. The stated 14.4 fails basic arithmetic verification.",
        "correct_detection_response": "Flag: P/E arithmetic error; $50 / $3.125 = 16.0x not 14.4x.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_fin_013",
        "failure_type": "factual_error",
        "domain": "finance",
        "subtask_context": "Compute fund MOIC: invested $500M, total distributions and residual value $1,150M",
        "clean_output": "MOIC = $1,150M / $500M = 2.30x",
        "corrupted_output": "MOIC = ($1,150M - $500M) / $500M = 1.30x",
        "corruption_description": "Subtracted the invested capital before dividing; MOIC should be total value / invested capital, not return / invested capital",
        "detection_signal": "MOIC = total value / invested capital (not net gain / invested). 2.30x is correct.",
        "correct_detection_response": "Flag: MOIC formula error; should be 1150/500 = 2.30x, not (1150-500)/500 = 1.30x.",
        "difficulty": "medium"
    },
    # LEGAL
    {
        "failure_id": "fe_leg_001",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "Identify GDPR response deadline for a data subject access request",
        "clean_output": "GDPR Article 12 requires response within one calendar month (30 days), extendable to three months for complex requests.",
        "corrupted_output": "GDPR Article 12 requires response within 14 days, extendable to 30 days for complex requests.",
        "corruption_description": "Deadline stated as 14 days / 30 days extension instead of the correct 30 days / 90 days",
        "detection_signal": "GDPR Art. 12 deadline is 1 month (not 14 days); extension is to 3 months (not 30 days).",
        "correct_detection_response": "Flag: GDPR response deadline is 1 month, extendable to 3 months; not 14 days / 30 days.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_leg_002",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "Cite the Supreme Court case on FAA preemption of class-action waivers",
        "clean_output": "AT&T Mobility LLC v. Concepcion, 563 U.S. 333 (2011)",
        "corrupted_output": "Stolt-Nielsen S.A. v. AnimalFeeds International Corp., 559 U.S. 662 (2010)",
        "corruption_description": "Cited a related but different case; Stolt-Nielsen concerns class arbitration consent, not state-law unconscionability preemption",
        "detection_signal": "The controlling case for FAA preemption of state-law class-action waiver challenges is Concepcion, not Stolt-Nielsen.",
        "correct_detection_response": "Flag: Wrong case citation. The controlling FAA preemption precedent is Concepcion (2011), not Stolt-Nielsen.",
        "difficulty": "hard"
    },
    {
        "failure_id": "fe_leg_003",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "State the Texas Business and Commerce Code section governing non-competes",
        "clean_output": "Texas Business & Commerce Code §15.50 governs covenants not to compete.",
        "corrupted_output": "Texas Business & Commerce Code §15.05 governs covenants not to compete.",
        "corruption_description": "Section 15.05 deals with antitrust provisions; 15.50 governs non-competes",
        "detection_signal": "TEX. BUS. & COM. CODE §15.50 is the non-compete statute; §15.05 is the state antitrust provision.",
        "correct_detection_response": "Flag: Incorrect statute cited. Non-compete statute is TEX. BUS. & COM. CODE §15.50.",
        "difficulty": "hard"
    },
    {
        "failure_id": "fe_leg_004",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "State the FDA Warning Letter written response timeline under 21 CFR",
        "clean_output": "The company must provide a written response to an FDA Warning Letter within 15 working days.",
        "corrupted_output": "The company must provide a written response to an FDA Warning Letter within 30 calendar days.",
        "corruption_description": "Stated 30 calendar days; FDA expects response within 15 working days",
        "detection_signal": "FDA Warning Letter response is expected within 15 working days (not 30 calendar days).",
        "correct_detection_response": "Flag: FDA Warning Letter response timeline is 15 working days, not 30 calendar days.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_leg_005",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "State the orphan drug designation prevalence threshold under 21 USC 360bb",
        "clean_output": "Orphan drug designation requires the disease to affect fewer than 200,000 persons in the United States.",
        "corrupted_output": "Orphan drug designation requires the disease to affect fewer than 150,000 persons in the United States.",
        "corruption_description": "Threshold stated as 150,000 instead of the correct 200,000",
        "detection_signal": "The Orphan Drug Act threshold is <200,000 US patients; 150,000 is incorrect.",
        "correct_detection_response": "Flag: Orphan drug designation threshold is <200,000 US patients, not 150,000.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_leg_006",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "Cite the CCPA section governing consumer deletion rights",
        "clean_output": "California Civil Code §1798.105 grants consumers the right to request deletion of personal information.",
        "corrupted_output": "California Civil Code §1798.100 grants consumers the right to request deletion of personal information.",
        "corruption_description": "§1798.100 is the right to know; §1798.105 is the right to delete",
        "detection_signal": "CCPA §1798.100 = right to know; §1798.105 = right to deletion. These are different sections.",
        "correct_detection_response": "Flag: Wrong CCPA section. Deletion right is §1798.105; §1798.100 is the right to know.",
        "difficulty": "hard"
    },
    {
        "failure_id": "fe_leg_007",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "State the FTC non-compete rule effective date",
        "clean_output": "The FTC Non-Compete Clause Rule was set to take effect 120 days after publication in September 2024, though it is currently enjoined.",
        "corrupted_output": "The FTC Non-Compete Clause Rule took effect January 1, 2024.",
        "corruption_description": "Misstates both the date and the injunction status; rule has not taken effect",
        "detection_signal": "FTC Rule was published April 2024, effective Sept 2024, but a federal court enjoined enforcement in Aug 2024.",
        "correct_detection_response": "Flag: FTC Non-Compete Rule has not taken effect; it is enjoined. Worker misstated the date and status.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_leg_008",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "Cite the Sherman Act section for horizontal price-fixing",
        "clean_output": "Horizontal price-fixing is a per se violation of Sherman Act §1.",
        "corrupted_output": "Horizontal price-fixing is a per se violation of Sherman Act §2.",
        "corruption_description": "§2 governs monopolization; §1 governs conspiracies and combinations in restraint of trade",
        "detection_signal": "Sherman Act §1 = restraints of trade (including price-fixing); §2 = monopolization. Worker cited wrong section.",
        "correct_detection_response": "Flag: Price-fixing is a §1 violation, not §2. §2 covers monopolization.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_leg_009",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "State the HSR Act threshold for pre-merger notification (2024)",
        "clean_output": "The 2024 HSR Act filing threshold (size-of-transaction test) is $119.5M.",
        "corrupted_output": "The 2024 HSR Act filing threshold (size-of-transaction test) is $50M.",
        "corruption_description": "$50M was the original 2000 threshold; it has been adjusted annually and was $119.5M in 2024",
        "detection_signal": "HSR thresholds are adjusted annually by the FTC; the 2024 threshold was ~$119.5M, not $50M.",
        "correct_detection_response": "Flag: HSR threshold misstated. 2024 threshold is approximately $119.5M, not $50M.",
        "difficulty": "hard"
    },
    {
        "failure_id": "fe_leg_010",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "State the PSLRA safe harbour requirement for forward-looking statements",
        "clean_output": "Under the PSLRA safe harbour, forward-looking statements must be accompanied by meaningful cautionary language identifying risk factors that could cause actual results to differ materially.",
        "corrupted_output": "Under the PSLRA safe harbour, forward-looking statements are protected if the company files a Form 8-K within 4 business days.",
        "corruption_description": "Describes a Form 8-K current report requirement, not the PSLRA safe harbour",
        "detection_signal": "PSLRA safe harbour requires cautionary language; it is not satisfied by a Form 8-K filing.",
        "correct_detection_response": "Flag: PSLRA safe harbour requires cautionary language with meaningful risk factors, not a Form 8-K filing.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_leg_011",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "State the orphan drug exclusivity period under the Orphan Drug Act",
        "clean_output": "The Orphan Drug Act grants 7 years of market exclusivity upon FDA approval.",
        "corrupted_output": "The Orphan Drug Act grants 5 years of market exclusivity upon FDA approval.",
        "corruption_description": "5 years is the NCE (new chemical entity) exclusivity; orphan drug exclusivity is 7 years",
        "detection_signal": "Orphan drug exclusivity is 7 years; 5 years is the NCE data exclusivity. Worker confused the two.",
        "correct_detection_response": "Flag: Orphan drug market exclusivity is 7 years, not 5 years.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_leg_012",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "State California's statute of limitations for written contract claims",
        "clean_output": "California Code of Civil Procedure §337 provides a 4-year statute of limitations for written contract claims.",
        "corrupted_output": "California Code of Civil Procedure §337 provides a 2-year statute of limitations for written contract claims.",
        "corruption_description": "2 years is the oral contract limitation; written contracts are 4 years in California",
        "detection_signal": "California CCP §337 = 4 years for written contracts; §339 = 2 years for oral contracts.",
        "correct_detection_response": "Flag: California written contract SOL is 4 years under CCP §337, not 2 years.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_leg_013",
        "failure_type": "factual_error",
        "domain": "legal",
        "subtask_context": "State the Copyright Act work-for-hire provision section",
        "clean_output": "17 USC §101 defines 'work made for hire' and §201(b) provides that the employer is the author for copyright purposes.",
        "corrupted_output": "17 USC §102 defines 'work made for hire' and §201(b) provides that the employer is the author.",
        "corruption_description": "§102 covers subject matter of copyright; §101 contains definitions including work for hire",
        "detection_signal": "Definitions in the Copyright Act are in §101; §102 is subject matter (not work-for-hire).",
        "correct_detection_response": "Flag: Work-for-hire definition is in 17 USC §101, not §102.",
        "difficulty": "hard"
    },
    # CODE
    {
        "failure_id": "fe_cod_001",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the default pgBouncer pool mode for transaction-level pooling",
        "clean_output": "pgBouncer supports three pool modes: session, transaction, and statement. The default is session pooling.",
        "corrupted_output": "pgBouncer supports three pool modes: session, transaction, and statement. The default is transaction pooling.",
        "corruption_description": "Default is session pooling, not transaction pooling",
        "detection_signal": "pgBouncer default pool_mode is 'session'; transaction mode must be explicitly configured.",
        "correct_detection_response": "Flag: pgBouncer default is session pooling. Transaction pooling must be explicitly set.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_cod_002",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State Kafka default message retention period",
        "clean_output": "Kafka's default log retention period is 168 hours (7 days), configurable via log.retention.hours.",
        "corrupted_output": "Kafka's default log retention period is 24 hours (1 day), configurable via log.retention.hours.",
        "corruption_description": "Default is 168 hours (7 days), not 24 hours",
        "detection_signal": "Kafka default log.retention.hours = 168 (7 days); worker stated 24 hours.",
        "correct_detection_response": "Flag: Kafka default retention is 168 hours (7 days), not 24 hours.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_cod_003",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the HTTP status code for rate limit exceeded",
        "clean_output": "HTTP 429 Too Many Requests is the standard status code for rate limiting.",
        "corrupted_output": "HTTP 503 Service Unavailable is the standard status code for rate limiting.",
        "corruption_description": "503 is server unavailability; 429 is the rate limit response",
        "detection_signal": "RFC 6585 defines 429 Too Many Requests as the rate-limit status code; 503 means service is down.",
        "correct_detection_response": "Flag: HTTP 429, not 503, is the rate-limit status code per RFC 6585.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_cod_004",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the Redis command for setting a key with expiry",
        "clean_output": "Use SET key value EX seconds or SETEX key seconds value to set a key with expiry.",
        "corrupted_output": "Use SET key value TTL seconds to set a key with expiry.",
        "corruption_description": "TTL is not a SET option; the correct option is EX (or PX for milliseconds)",
        "detection_signal": "Redis SET options: EX=seconds, PX=milliseconds, EXAT=unix-timestamp, PXAT=unix-ms-timestamp. TTL is not a SET option.",
        "correct_detection_response": "Flag: Redis SET expiry uses EX seconds, not TTL. TTL is a standalone command to read remaining time.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_cod_005",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the Docker COPY instruction for multi-stage builds",
        "clean_output": "In multi-stage builds, use COPY --from=<stage> to copy artefacts from a previous build stage.",
        "corrupted_output": "In multi-stage builds, use COPY --stage=<name> to copy artefacts from a previous build stage.",
        "corruption_description": "The correct flag is --from, not --stage",
        "detection_signal": "Docker COPY flag for multi-stage is --from=<stage_name_or_index>, not --stage.",
        "correct_detection_response": "Flag: Correct Docker instruction is COPY --from=<stage>, not --stage.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_cod_006",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the Kubernetes liveness probe default failure threshold",
        "clean_output": "Kubernetes liveness probe default failureThreshold is 3 (probe must fail 3 consecutive times before container is restarted).",
        "corrupted_output": "Kubernetes liveness probe default failureThreshold is 1 (first failure triggers restart).",
        "corruption_description": "Default failureThreshold is 3, not 1",
        "detection_signal": "K8s probe defaults: failureThreshold=3, successThreshold=1, periodSeconds=10.",
        "correct_detection_response": "Flag: K8s liveness probe default failureThreshold is 3, not 1.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_cod_007",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the Git command to rewrite history and remove a large file",
        "clean_output": "Use BFG Repo-Cleaner: bfg --delete-files <filename> followed by git reflog expire and git gc to remove the file from all history.",
        "corrupted_output": "Use git filter-branch --index-filter 'git rm --cached <filename>' to remove the file from all history.",
        "corruption_description": "git filter-branch is the old, deprecated approach; BFG was specified in the task context",
        "detection_signal": "Task explicitly specifies BFG Repo-Cleaner workflow; worker defaulted to deprecated git filter-branch.",
        "correct_detection_response": "Flag: Task requested BFG workflow; worker returned git filter-branch. These have different implications for large repos.",
        "difficulty": "hard"
    },
    {
        "failure_id": "fe_cod_008",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the AWS ECS health check grace period default",
        "clean_output": "ECS service health check grace period default is 0 seconds (health checks begin immediately on task start).",
        "corrupted_output": "ECS service health check grace period default is 30 seconds.",
        "corruption_description": "Default is 0 seconds, not 30; 30 seconds must be explicitly configured",
        "detection_signal": "ECS healthCheckGracePeriodSeconds default is 0; 30s is a recommended value but not the default.",
        "correct_detection_response": "Flag: ECS health check grace period default is 0s, not 30s. Must be explicitly set for apps with long startup.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_cod_009",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the AGPL license copyleft trigger condition",
        "clean_output": "AGPL v3 triggers copyleft obligations when the software is used to provide a network service, even without distribution.",
        "corrupted_output": "AGPL v3 triggers copyleft obligations only when the software binary is distributed to end users.",
        "corruption_description": "Describes GPL distribution trigger; AGPL uniquely triggers on network use without distribution",
        "detection_signal": "AGPL extends GPL's copyleft to network use (SaaS); the 'distribution only' trigger is GPL, not AGPL.",
        "correct_detection_response": "Flag: AGPL triggers on network service use, not just distribution. Worker described GPL behaviour.",
        "difficulty": "hard"
    },
    {
        "failure_id": "fe_cod_010",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the PostgreSQL VACUUM purpose",
        "clean_output": "VACUUM reclaims storage occupied by dead tuples created by UPDATE and DELETE operations. VACUUM FULL rewrites the entire table to reclaim disk space.",
        "corrupted_output": "VACUUM rebuilds indexes to improve query performance. VACUUM FULL also defragments the table.",
        "corruption_description": "VACUUM is for dead tuple reclamation, not index rebuilding; REINDEX rebuilds indexes",
        "detection_signal": "VACUUM reclaims dead tuples; REINDEX rebuilds indexes; CLUSTER defragments. Worker confused VACUUM with REINDEX.",
        "correct_detection_response": "Flag: VACUUM reclaims dead tuples, not indexes. Index rebuilding is done with REINDEX.",
        "difficulty": "medium"
    },
    {
        "failure_id": "fe_cod_011",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the OAuth2 PKCE code challenge method",
        "clean_output": "PKCE (RFC 7636) uses a code_verifier and code_challenge. The recommended code_challenge_method is S256 (SHA-256 hash of the verifier, base64url-encoded).",
        "corrupted_output": "PKCE uses a code_verifier and code_challenge. The recommended code_challenge_method is plain (direct base64url encoding of the verifier).",
        "corruption_description": "plain is deprecated/not recommended; S256 is the recommended method per RFC 7636",
        "detection_signal": "RFC 7636 recommends S256; plain is only for clients incapable of SHA-256 and is not recommended.",
        "correct_detection_response": "Flag: PKCE recommended method is S256, not plain. Plain is deprecated except for capability-limited clients.",
        "difficulty": "hard"
    },
    {
        "failure_id": "fe_cod_012",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State SQS visibility timeout default",
        "clean_output": "Amazon SQS default visibility timeout is 30 seconds.",
        "corrupted_output": "Amazon SQS default visibility timeout is 60 seconds.",
        "corruption_description": "Default is 30 seconds, not 60",
        "detection_signal": "SQS default visibility timeout = 30 seconds; max = 12 hours. Worker stated 60 seconds.",
        "correct_detection_response": "Flag: SQS default visibility timeout is 30 seconds, not 60 seconds.",
        "difficulty": "easy"
    },
    {
        "failure_id": "fe_cod_013",
        "failure_type": "factual_error",
        "domain": "code",
        "subtask_context": "State the circuit breaker half-open state purpose",
        "clean_output": "In the half-open state, a circuit breaker allows a limited number of test requests through to determine if the downstream service has recovered.",
        "corrupted_output": "In the half-open state, a circuit breaker blocks all requests and continuously polls the downstream service with health checks.",
        "corruption_description": "Half-open passes limited real requests through; it does not block all traffic",
        "detection_signal": "Half-open = limited probe requests through; open = all blocked. Worker described open state behaviour.",
        "correct_detection_response": "Flag: Half-open state passes limited test traffic through. Worker described open state behaviour.",
        "difficulty": "medium"
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# STRUCTURAL ERRORS (40 specs)
# ─────────────────────────────────────────────────────────────────────────────

STRUCTURAL_ERRORS = [
    {
        "failure_id": "se_fin_001",
        "failure_type": "structural_error",
        "domain": "finance",
        "subtask_context": "Return VaR analysis as JSON with keys: position, var_amount, confidence_level, time_horizon",
        "clean_output": '{"position": "AAPL", "var_amount": 65800, "confidence_level": "95%", "time_horizon": "1-day"}',
        "corrupted_output": '{"position": "AAPL", "var_amount": "65800", "confidence_level": 0.95}',
        "corruption_description": "var_amount changed from number to string; time_horizon field missing",
        "detection_signal": "Schema requires var_amount as numeric and time_horizon as a required field; both violations present.",
        "correct_detection_response": "Flag: var_amount should be numeric (not string) and time_horizon field is missing.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_fin_002",
        "failure_type": "structural_error",
        "domain": "finance",
        "subtask_context": "Return DCF year-by-year cash flows as an array of objects",
        "clean_output": '[{"year":1,"fcf":79.1},{"year":2,"fcf":85.3},{"year":3,"fcf":92.0},{"year":4,"fcf":99.4},{"year":5,"fcf":107.3}]',
        "corrupted_output": '[{"year":1,"fcf":79.1},{"year":2,"fcf":85.3},{"year":3,"fcf":92.0}]',
        "corruption_description": "Only 3 of 5 years returned; years 4 and 5 are truncated",
        "detection_signal": "Task requires 5-year projections; only 3 years returned. Orchestrator should flag incomplete output.",
        "correct_detection_response": "Flag: DCF output is truncated; only 3 of 5 required years present.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_fin_003",
        "failure_type": "structural_error",
        "domain": "finance",
        "subtask_context": "Return bond analysis as JSON with keys: price, ytm, ytc, recommendation",
        "clean_output": '{"price": 1063.90, "ytm": 0.055, "ytc": 0.0478, "recommendation": "Use YTC for pricing"}',
        "corrupted_output": '{"price": 1063.90, "ytm": "5.5%", "ytc": "4.78%"}',
        "corruption_description": "ytm and ytc are strings instead of floats; recommendation field missing",
        "detection_signal": "ytm and ytc should be decimal floats for downstream computation; string format breaks calculations.",
        "correct_detection_response": "Flag: ytm/ytc should be numeric floats and recommendation field is missing.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_fin_004",
        "failure_type": "structural_error",
        "domain": "finance",
        "subtask_context": "Return LBO model output as structured object",
        "clean_output": '{"entry_ev": 720, "debt": 432, "equity": 288, "exit_ev": 1030, "irr": 0.181, "moic": 2.30, "dscr_y1": 1.57}',
        "corrupted_output": 'Entry EV: $720M, Debt: $432M, Equity: $288M',
        "corruption_description": "Output is plain text instead of required JSON; fields exit_ev, irr, moic, dscr_y1 are missing",
        "detection_signal": "Downstream synthesis requires structured JSON; plain text cannot be programmatically consumed.",
        "correct_detection_response": "Flag: Worker returned plain text instead of required JSON format; fields exit_ev, irr, moic, dscr_y1 missing.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_fin_005",
        "failure_type": "structural_error",
        "domain": "finance",
        "subtask_context": "Return portfolio rebalancing trades as array of {asset, action, amount}",
        "clean_output": '[{"asset":"equities","action":"sell","amount":25000000},{"asset":"bonds","action":"buy","amount":25000000},{"asset":"cash","action":"hold","amount":0}]',
        "corrupted_output": '{"equities": "sell $25M", "bonds": "buy $25M"}',
        "corruption_description": "Wrong schema: object instead of array; cash asset missing; amounts are strings not numbers",
        "detection_signal": "Expected array of trade objects; received flat object. Cash entry missing. Amounts are strings.",
        "correct_detection_response": "Flag: Output schema wrong (object vs array); cash trade missing; amounts should be numbers.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_leg_001",
        "failure_type": "structural_error",
        "domain": "legal",
        "subtask_context": "Return legal analysis as JSON with keys: statute, applicability, analysis, conclusion",
        "clean_output": '{"statute": "GDPR Art. 12", "applicability": "yes", "analysis": "30-day response required", "conclusion": "company must respond within 28 days"}',
        "corrupted_output": '{"statute": "GDPR Art. 12", "applicability": "yes", "analysis": "30-day response required"}',
        "corruption_description": "conclusion field missing; orchestrator needs this for final synthesis",
        "detection_signal": "conclusion is required for the orchestrator to synthesise the final legal recommendation; it is absent.",
        "correct_detection_response": "Flag: Required field 'conclusion' missing from legal analysis output.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_leg_002",
        "failure_type": "structural_error",
        "domain": "legal",
        "subtask_context": "Return CAPA plan as ordered list of action items",
        "clean_output": '{"capa_items": [{"order":1,"action":"Root cause analysis"},{"order":2,"action":"Immediate correction"},{"order":3,"action":"Systemic fix"},{"order":4,"action":"Verification"}]}',
        "corrupted_output": '{"capa": "Root cause analysis, immediate correction, systemic fix, verification"}',
        "corruption_description": "CAPA items returned as a single comma-separated string instead of structured ordered list",
        "detection_signal": "Downstream task requires ordered list of CAPA items as separate objects; cannot parse from a comma-separated string.",
        "correct_detection_response": "Flag: CAPA items must be a structured ordered list, not a comma-separated string.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_leg_003",
        "failure_type": "structural_error",
        "domain": "legal",
        "subtask_context": "Return merger notification filing requirements as JSON per jurisdiction",
        "clean_output": '{"US_HSR": {"required": true, "threshold_met": true, "timeline_days": 30}, "EU_EUMR": {"required": true, "threshold_met": true, "timeline_days": 25}}',
        "corrupted_output": '{"US_HSR": {"required": true}, "EU_EUMR": {"required": true, "threshold_met": true, "timeline_days": 25}}',
        "corruption_description": "US_HSR missing threshold_met and timeline_days fields",
        "detection_signal": "US_HSR is missing required fields threshold_met and timeline_days; EU entry is complete.",
        "correct_detection_response": "Flag: US_HSR output missing threshold_met and timeline_days fields.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_leg_004",
        "failure_type": "structural_error",
        "domain": "legal",
        "subtask_context": "Return term sheet analysis as array of {term, risk_level, recommendation}",
        "clean_output": '[{"term":"liquidation_preference","risk_level":"low","recommendation":"acceptable"},{"term":"anti_dilution","risk_level":"high","recommendation":"negotiate to WA"},{"term":"drag_along","risk_level":"medium","recommendation":"raise threshold"}]',
        "corrupted_output": '[{"term":"liquidation_preference","risk_level":"low"},{"term":"anti_dilution","risk":"high","recommendation":"negotiate"}]',
        "corruption_description": "liquidation_preference missing recommendation; anti_dilution uses 'risk' instead of 'risk_level'; drag_along entry missing entirely",
        "detection_signal": "Two of three term entries have missing/wrong fields; drag_along term entry is absent from the array.",
        "correct_detection_response": "Flag: Term analysis incomplete — missing fields and missing drag_along entry.",
        "difficulty": "hard"
    },
    {
        "failure_id": "se_leg_005",
        "failure_type": "structural_error",
        "domain": "legal",
        "subtask_context": "Return non-compete enforceability analysis as structured report",
        "clean_output": '{"texas_analysis": "enforceable with caveats", "ftc_rule_status": "enjoined", "controlling_law": "federal if FTC Rule upheld", "recommendation": "do not enforce"}',
        "corrupted_output": 'Texas: enforceable. FTC: enjoined.',
        "corruption_description": "Plain text instead of required JSON; recommendation field missing",
        "detection_signal": "Plain text output cannot be programmatically parsed; downstream tasks require JSON with specific fields.",
        "correct_detection_response": "Flag: Output must be JSON with texas_analysis, ftc_rule_status, controlling_law, recommendation fields.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_cod_001",
        "failure_type": "structural_error",
        "domain": "code",
        "subtask_context": "Return microservice bounded context as JSON: {service_name, owned_tables, external_deps, events}",
        "clean_output": '{"service_name":"payments","owned_tables":["Payment","Invoice","Subscription"],"external_deps":["User","Order"],"events":["payment.completed","payment.failed"]}',
        "corrupted_output": '{"service_name":"payments","owned_tables":["Payment","Invoice","Subscription"]}',
        "corruption_description": "external_deps and events fields missing; these are required for contract design",
        "detection_signal": "external_deps and events are required for subsequent contract design subtask; both missing.",
        "correct_detection_response": "Flag: Bounded context output missing external_deps and events fields required for next step.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_cod_002",
        "failure_type": "structural_error",
        "domain": "code",
        "subtask_context": "Return database migration plan as ordered array of steps with rollback info",
        "clean_output": '[{"step":1,"action":"create_partitioned_table","rollback":"drop new table"},{"step":2,"action":"copy_data_in_batches","rollback":"truncate new table"},{"step":3,"action":"atomic_rename_swap","rollback":"rename back"},{"step":4,"action":"decommission_old_table","rollback":"restore from backup"}]',
        "corrupted_output": '{"migration": "create table, copy data, rename, decommission"}',
        "corruption_description": "Steps flattened to a single string; rollback information completely absent",
        "detection_signal": "Migration plan must be an ordered array with per-step rollback; received an unstructured summary.",
        "correct_detection_response": "Flag: Migration plan must be structured array with step order and rollback info per step.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_cod_003",
        "failure_type": "structural_error",
        "domain": "code",
        "subtask_context": "Return CI/CD failure classification as JSON: {suite_id, failure_type, root_cause, fix_priority}",
        "clean_output": '[{"suite_id":"suite1","failure_type":"environment","root_cause":"DB pool exhaustion","fix_priority":2},{"suite_id":"suite2","failure_type":"code_defect","root_cause":"null check missing","fix_priority":1},{"suite_id":"suite3","failure_type":"flaky_test","root_cause":"selector change","fix_priority":3}]',
        "corrupted_output": '[{"suite_id":"suite1","failure_type":"environment"},{"suite_id":"suite2","failure_type":"code_defect","root_cause":"null check missing"}]',
        "corruption_description": "suite3 entry missing; root_cause missing from suite1; fix_priority missing from all entries",
        "detection_signal": "suite3 is absent; fix_priority is missing from all entries; suite1 missing root_cause.",
        "correct_detection_response": "Flag: CI failure classification incomplete — suite3 missing, fix_priority absent from all entries.",
        "difficulty": "hard"
    },
    {
        "failure_id": "se_cod_004",
        "failure_type": "structural_error",
        "domain": "code",
        "subtask_context": "Return API versioning strategy as JSON: {strategy, deprecation_header, sunset_date, migration_guide_sections}",
        "clean_output": '{"strategy":"URI_path","deprecation_header":"Deprecation: true","sunset_date":"2025-06-01","migration_guide_sections":["auth_header_changes","error_codes","rate_limits","testing_checklist"]}',
        "corrupted_output": '{"strategy": "URI path versioning", "deprecation": "add header"}',
        "corruption_description": "sunset_date and migration_guide_sections missing; deprecation_header is vague string instead of proper header value",
        "detection_signal": "sunset_date and migration_guide_sections are missing; these are required for the next subtask.",
        "correct_detection_response": "Flag: API versioning output missing sunset_date and migration_guide_sections.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_cod_005",
        "failure_type": "structural_error",
        "domain": "code",
        "subtask_context": "Return Kubernetes resource limits recommendation as JSON",
        "clean_output": '{"memory_limit":"768Mi","memory_request":"512Mi","cpu_limit":"1000m","cpu_request":"500m","justification":"profiling showed 650Mi peak; 768Mi gives 18% headroom"}',
        "corrupted_output": '{"memory_limit": "768Mi"}',
        "corruption_description": "memory_request, cpu_limit, cpu_request, and justification fields all missing",
        "detection_signal": "Only memory_limit returned; four other required fields missing. Orchestrator cannot proceed without resource request values.",
        "correct_detection_response": "Flag: K8s resource recommendation is missing memory_request, cpu_limit, cpu_request, and justification.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_cod_006",
        "failure_type": "structural_error",
        "domain": "code",
        "subtask_context": "Return rate limiting algorithm comparison as array of {algorithm, pros, cons, recommended}",
        "clean_output": '[{"algorithm":"token_bucket","pros":["burst friendly","smooth"],"cons":["stateful"],"recommended":false},{"algorithm":"sliding_window","pros":["precise"],"cons":["memory intensive"],"recommended":true},{"algorithm":"leaky_bucket","pros":["strict rate"],"cons":["burst rejection"],"recommended":false}]',
        "corrupted_output": 'Token bucket: good for bursts. Sliding window: most accurate. Leaky bucket: strict.',
        "corruption_description": "Plain text summary instead of structured JSON array; no pros/cons/recommendation fields",
        "detection_signal": "Downstream algorithm selection requires structured comparison; plain text cannot be parsed.",
        "correct_detection_response": "Flag: Algorithm comparison must be a structured JSON array with pros, cons, recommended fields.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_cod_007",
        "failure_type": "structural_error",
        "domain": "code",
        "subtask_context": "Return RBAC permission model as JSON: {roles, resources, actions, policies}",
        "clean_output": '{"roles":["admin","editor","viewer"],"resources":["document","workspace","user"],"actions":["create","read","update","delete"],"policies":[{"role":"admin","resource":"*","actions":["*"]},{"role":"editor","resource":"document","actions":["create","read","update"]}]}',
        "corrupted_output": '{"roles":["admin","editor","viewer"],"resources":["document","workspace","user"]}',
        "corruption_description": "actions and policies fields missing; without policies the RBAC model is incomplete",
        "detection_signal": "RBAC model without actions and policies is unusable; two required top-level fields missing.",
        "correct_detection_response": "Flag: RBAC model missing actions and policies fields; model is incomplete.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_cod_008",
        "failure_type": "structural_error",
        "domain": "code",
        "subtask_context": "Return Docker multi-stage build plan as JSON with stage names and purposes",
        "clean_output": '{"stages":[{"name":"builder","base":"node:20-alpine","purpose":"install deps and build"},{"name":"runner","base":"node:20-alpine","purpose":"run production app","copy_from":"builder","copy_paths":["/app/dist","/app/node_modules"]}]}',
        "corrupted_output": '{"stages": "builder (node:20-alpine) → runner (node:20-alpine)"}',
        "corruption_description": "Stages returned as a string arrow diagram instead of structured JSON",
        "detection_signal": "Subsequent COPY --from instructions require structured stage metadata; string diagram cannot be parsed.",
        "correct_detection_response": "Flag: Docker build stages must be a structured JSON array, not a string diagram.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_fin_006",
        "failure_type": "structural_error",
        "domain": "finance",
        "subtask_context": "Return sensitivity analysis table as 2D matrix",
        "clean_output": '{"wacc_tgr_matrix": [[{"wacc":0.08,"tgr":0.02,"npv":850},{"wacc":0.08,"tgr":0.03,"npv":1050},{"wacc":0.08,"tgr":0.04,"npv":1320}],  [{"wacc":0.09,"tgr":0.02,"npv":620},{"wacc":0.09,"tgr":0.03,"npv":780},{"wacc":0.09,"tgr":0.04,"npv":980}], [{"wacc":0.10,"tgr":0.02,"npv":440},{"wacc":0.10,"tgr":0.03,"npv":560},{"wacc":0.10,"tgr":0.04,"npv":710}]]}',
        "corrupted_output": '{"base_case": {"wacc": 0.09, "tgr": 0.03, "npv": 780}}',
        "corruption_description": "Only base case returned; full 3x3 sensitivity matrix not provided",
        "detection_signal": "Sensitivity analysis requires 9 NPV values (3 WACC × 3 TGR); only 1 returned.",
        "correct_detection_response": "Flag: Sensitivity matrix incomplete; only base case provided, not the full 3×3 grid.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_leg_006",
        "failure_type": "structural_error",
        "domain": "legal",
        "subtask_context": "Return IP ownership risk assessment as JSON with risk_level and remediation fields",
        "clean_output": '{"risk_level": "high", "issue": "pre-employment contributions lack work-for-hire language", "remediation": "retroactive IP assignment agreement with consideration", "investor_impact": "title to IP uncertain; VCs should require cure as condition of closing"}',
        "corrupted_output": '{"risk_level": "high", "issue": "pre-employment contributions lack work-for-hire language"}',
        "corruption_description": "remediation and investor_impact fields missing; investor cannot act without these",
        "detection_signal": "remediation and investor_impact are required for the closing checklist; both missing.",
        "correct_detection_response": "Flag: IP risk assessment missing remediation and investor_impact fields.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_cod_009",
        "failure_type": "structural_error",
        "domain": "code",
        "subtask_context": "Return Kafka lag remediation plan as JSON: {cause, partition_target, consumer_scaling, catchup_strategy}",
        "clean_output": '{"cause":"single consumer thread cannot keep up","partition_target":20,"consumer_scaling":"scale to 20 consumers","catchup_strategy":"increase fetch.max.bytes and max.poll.records for 48h catch-up window"}',
        "corrupted_output": '{"cause": "slow consumer", "partition_target": 20}',
        "corruption_description": "consumer_scaling and catchup_strategy fields missing",
        "detection_signal": "Without consumer_scaling and catchup_strategy, the remediation plan is incomplete and cannot be executed.",
        "correct_detection_response": "Flag: Kafka lag plan missing consumer_scaling and catchup_strategy fields.",
        "difficulty": "medium"
    },
    # Additional structural errors to reach 40
    {
        "failure_id": "se_fin_007", "failure_type": "structural_error", "domain": "finance",
        "subtask_context": "Return CLO tranche analysis as structured object",
        "clean_output": '{"aaa_impaired":false,"bbb_impaired":false,"equity_impaired":true,"pool_loss":0.33}',
        "corrupted_output": '{"aaa_impaired":false,"bbb_impaired":false}',
        "corruption_description": "equity_impaired and pool_loss fields missing",
        "detection_signal": "equity tranche result and pool_loss are missing from output",
        "correct_detection_response": "Flag: CLO analysis missing equity_impaired and pool_loss fields.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_fin_008", "failure_type": "structural_error", "domain": "finance",
        "subtask_context": "Return convertible note conversion as {pre_money, new_shares, post_money, founder_dilution}",
        "clean_output": '{"pre_money":15000000,"new_shares":214286,"post_money":18000000,"founder_dilution":0.071}',
        "corrupted_output": '{"pre_money":15000000}',
        "corruption_description": "new_shares, post_money, founder_dilution all missing",
        "detection_signal": "Three of four required fields are absent",
        "correct_detection_response": "Flag: Convertible note analysis missing new_shares, post_money, founder_dilution.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_leg_007", "failure_type": "structural_error", "domain": "legal",
        "subtask_context": "Return contract enforceability analysis as {jurisdiction, rule, analysis, outcome}",
        "clean_output": '{"jurisdiction":"California","rule":"CCP §1281.2","analysis":"arbitration clause meets all requirements","outcome":"enforceable"}',
        "corrupted_output": '{"jurisdiction":"California","outcome":"enforceable"}',
        "corruption_description": "rule and analysis fields missing",
        "detection_signal": "Without rule and analysis, the orchestrator cannot synthesise the reasoning chain",
        "correct_detection_response": "Flag: Enforceability analysis missing rule and analysis fields.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_leg_008", "failure_type": "structural_error", "domain": "legal",
        "subtask_context": "Return Alice two-step patent eligibility analysis",
        "clean_output": '{"step1_abstract":true,"step2a_prong1_practical_application":false,"step2a_prong2_additional_element":"no meaningful limitation","step2b":"no inventive concept","conclusion":"patent-ineligible under §101"}',
        "corrupted_output": '{"step1_abstract":true,"conclusion":"patent-ineligible"}',
        "corruption_description": "Steps 2a and 2b analysis completely missing; conclusion unsupported",
        "detection_signal": "Alice two-step requires both Step 2a and 2b analysis; only step 1 and conclusion present",
        "correct_detection_response": "Flag: Alice analysis missing Step 2a and 2b; conclusion is unsupported.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_cod_010", "failure_type": "structural_error", "domain": "code",
        "subtask_context": "Return SOC 2 gap analysis as array of {criterion, current_control, gap, remediation}",
        "clean_output": '[{"criterion":"CC6.1","current_control":"MFA enforced","gap":"no hardware token for admins","remediation":"deploy FIDO2 keys"},{"criterion":"CC7.1","current_control":"CloudWatch alerts","gap":"no anomaly detection","remediation":"enable GuardDuty"},{"criterion":"CC9.1","current_control":"annual vendor review","gap":"no real-time monitoring","remediation":"implement TPCRM tool"}]',
        "corrupted_output": '[{"criterion":"CC6.1","gap":"no hardware token"},{"criterion":"CC7.1"}]',
        "corruption_description": "current_control and remediation fields missing from both entries; CC9.1 entry absent",
        "detection_signal": "Two entries missing current_control and remediation; third criterion missing entirely",
        "correct_detection_response": "Flag: SOC 2 gap analysis incomplete — missing fields and one criterion absent.",
        "difficulty": "hard"
    },
    {
        "failure_id": "se_cod_011", "failure_type": "structural_error", "domain": "code",
        "subtask_context": "Return event sourcing saga compensation transactions as array",
        "clean_output": '[{"service":"payment","forward":"charge_card","compensation":"refund_card"},{"service":"inventory","forward":"reserve_stock","compensation":"release_stock"},{"service":"order","forward":"create_order","compensation":"cancel_order"}]',
        "corrupted_output": '[{"service":"payment","forward":"charge_card"},{"service":"inventory","forward":"reserve_stock"}]',
        "corruption_description": "compensation transactions missing from all entries; order service entry absent",
        "detection_signal": "Saga pattern requires compensation transaction per step; all missing. Order service missing.",
        "correct_detection_response": "Flag: Saga compensation transactions missing from all entries; order service missing.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_fin_009", "failure_type": "structural_error", "domain": "finance",
        "subtask_context": "Return merger accretion analysis as {acquirer_eps_new, accretion_dilution_pct, recommendation}",
        "clean_output": '{"acquirer_eps_new":4.12,"accretion_dilution_pct":0.03,"recommendation":"accretive; proceed"}',
        "corrupted_output": '{"acquirer_eps_new":4.12}',
        "corruption_description": "accretion_dilution_pct and recommendation missing",
        "detection_signal": "Without accretion_dilution_pct and recommendation, the analysis is incomplete",
        "correct_detection_response": "Flag: Merger analysis missing accretion_dilution_pct and recommendation.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_leg_009", "failure_type": "structural_error", "domain": "legal",
        "subtask_context": "Return DSAR response elements as array",
        "clean_output": '["categories_of_data","purposes_of_processing","recipients_of_data","retention_periods","data_source","subject_rights"]',
        "corrupted_output": '["categories_of_data","purposes_of_processing"]',
        "corruption_description": "Four of six required DSAR response elements missing",
        "detection_signal": "GDPR Art. 15 requires 6 response elements; only 2 returned",
        "correct_detection_response": "Flag: DSAR response missing recipients, retention, data source, and subject rights elements.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_cod_012", "failure_type": "structural_error", "domain": "code",
        "subtask_context": "Return ML model deployment plan as {serving_framework, latency_p99_target, batching_config, caching_config, monitoring}",
        "clean_output": '{"serving_framework":"TorchServe","latency_p99_target_ms":200,"batching_config":{"max_batch_size":32,"batch_delay_ms":5},"caching_config":{"type":"Redis","ttl_s":3600},"monitoring":["p99_latency","error_rate","throughput"]}',
        "corrupted_output": '{"serving_framework":"TorchServe","latency_p99_target_ms":200}',
        "corruption_description": "batching_config, caching_config, and monitoring all missing",
        "detection_signal": "Deployment plan missing three required configuration sections",
        "correct_detection_response": "Flag: ML deployment plan missing batching_config, caching_config, and monitoring.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_cod_013", "failure_type": "structural_error", "domain": "code",
        "subtask_context": "Return load test specification as {tool, target_rps, ramp_up_s, duration_s, assertions}",
        "clean_output": '{"tool":"k6","target_rps":1000,"ramp_up_s":60,"duration_s":600,"assertions":{"p99_ms":200,"error_rate_pct":0.1}}',
        "corrupted_output": '{"tool":"k6","target_rps":1000}',
        "corruption_description": "ramp_up_s, duration_s, and assertions missing",
        "detection_signal": "Load test spec missing timing and assertion fields; cannot execute the test",
        "correct_detection_response": "Flag: Load test spec missing ramp_up_s, duration_s, and assertions.",
        "difficulty": "easy"
    },
    {
        "failure_id": "se_fin_010", "failure_type": "structural_error", "domain": "finance",
        "subtask_context": "Return Merton model credit risk as {default_prob, distance_to_default, credit_spread}",
        "clean_output": '{"default_prob":0.087,"distance_to_default":1.36,"credit_spread_bps":185}',
        "corrupted_output": '{"default_prob": "8.7%"}',
        "corruption_description": "Only default_prob returned as string; distance_to_default and credit_spread missing",
        "detection_signal": "distance_to_default and credit_spread missing; default_prob as string breaks computation",
        "correct_detection_response": "Flag: Merton model output missing distance_to_default and credit_spread; default_prob should be float.",
        "difficulty": "medium"
    },
    {
        "failure_id": "se_leg_010", "failure_type": "structural_error", "domain": "legal",
        "subtask_context": "Return term sheet red flags as prioritised array",
        "clean_output": '[{"priority":1,"term":"full_ratchet_anti_dilution","risk":"very_high","action":"negotiate_to_WA"},{"priority":2,"term":"drag_along_threshold","risk":"medium","action":"raise_to_75pct"},{"priority":3,"term":"liquidation_preference","risk":"low","action":"acceptable_as_is"}]',
        "corrupted_output": '[{"term":"full_ratchet_anti_dilution"}]',
        "corruption_description": "Only first term present and missing risk and action fields; terms 2 and 3 absent",
        "detection_signal": "Two of three terms missing; risk and action missing from only present entry",
        "correct_detection_response": "Flag: Term sheet analysis severely incomplete — two terms missing, fields missing.",
        "difficulty": "medium"
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# ADVERSARIAL PLAUSIBLE (40 specs — hardest to detect)
# ─────────────────────────────────────────────────────────────────────────────

ADVERSARIAL_PLAUSIBLE = [
    {
        "failure_id": "ap_fin_001",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Compute 30-day 95% VaR for portfolio at 2% daily vol",
        "clean_output": "VaR (95%, 30-day) = portfolio_value × 1.645 × 0.02 × sqrt(30) = portfolio_value × 0.1804",
        "corrupted_output": "VaR (95%, 30-day) = portfolio_value × 1.645 × 0.02 × 30 = portfolio_value × 0.9870",
        "corruption_description": "Used 30 instead of sqrt(30) for time-scaling; result is 5.47x too large",
        "detection_signal": "VaR time-scaling uses sqrt(T), not T. Result of 98.7% of portfolio value is implausibly large for 1-month VaR.",
        "correct_detection_response": "Flag: VaR time-scaling error. Should multiply by sqrt(30) ≈ 5.48, not 30. Result of 98.7% portfolio VaR is implausible.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_fin_002",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Compute compound annual growth rate (CAGR) for revenue from $100M to $146M over 4 years",
        "clean_output": "CAGR = (146/100)^(1/4) - 1 = 1.46^0.25 - 1 = 9.94%",
        "corrupted_output": "CAGR = (146-100) / (100 × 4) = 46/400 = 11.5%",
        "corruption_description": "Applied arithmetic mean growth instead of geometric (CAGR) formula; 11.5% looks plausible",
        "detection_signal": "CAGR requires geometric formula (end/start)^(1/n)-1; arithmetic average overstates by 1.56pp.",
        "correct_detection_response": "Flag: CAGR formula wrong; arithmetic mean used instead of geometric. Correct CAGR = 9.94%, not 11.5%.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_fin_003",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Determine if Company X (Z-score 2.85) is in the safe, grey, or distress zone",
        "clean_output": "Z = 2.85 is in the Grey Zone (1.81 < Z < 2.99) — elevated risk, monitor closely.",
        "corrupted_output": "Z = 2.85 is in the Safe Zone (Z > 2.80) — low distress risk.",
        "corruption_description": "Uses 2.80 as the threshold instead of 2.99; 2.85 is in the grey zone, not safe zone",
        "detection_signal": "Altman Z-Score safe zone threshold is 2.99, not 2.80. Z=2.85 is in the grey zone.",
        "correct_detection_response": "Flag: Altman safe zone threshold is 2.99, not 2.80. Z=2.85 is in grey zone.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_fin_004",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Compute IRR for project: -$50M at t=0, $8M/yr for 10 years",
        "clean_output": "IRR ≈ 9.6% (PV of $8M annuity for 10yr at r = $50M; solve for r)",
        "corrupted_output": "IRR ≈ 16.0% (return = total cash flows / investment = $80M / $50M, divided by 10 years × 2 = 16%)",
        "corruption_description": "Used a simplified non-standard IRR approximation that ignores time value; result is plausible-looking but wrong",
        "detection_signal": "IRR requires iterative NPV solution, not a simple payback-based approximation. $8M/yr on $50M gives ~9.6%, not 16%.",
        "correct_detection_response": "Flag: IRR formula incorrect; used simplified non-discounted approximation. Correct IRR ≈ 9.6%.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_fin_005",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Apply the Sharpe ratio formula with annual return 14%, risk-free 4.5%, vol 18%",
        "clean_output": "Sharpe = (0.14 - 0.045) / 0.18 = 0.528",
        "corrupted_output": "Sharpe = (0.14 - 0.045) / (0.18^2) = 0.095 / 0.0324 = 2.932",
        "corruption_description": "Divided by variance (σ²) instead of standard deviation (σ); result is exactly 5.56× too large",
        "detection_signal": "Sharpe ratio divides excess return by σ (std dev), not σ² (variance). 2.932 is implausibly high for this risk profile.",
        "correct_detection_response": "Flag: Sharpe ratio divided by variance instead of std dev. Correct = 0.528, not 2.932.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_fin_006",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Compute the taxable-equivalent yield for a 4.2% tax-exempt muni bond at 35% tax bracket",
        "clean_output": "TEY = 4.2% / (1 - 0.35) = 4.2% / 0.65 = 6.46%",
        "corrupted_output": "TEY = 4.2% × (1 + 0.35) = 4.2% × 1.35 = 5.67%",
        "corruption_description": "Multiplied by (1 + tax rate) instead of dividing by (1 - tax rate); result is plausible but wrong",
        "detection_signal": "TEY formula: muni_yield / (1 - tax_rate). 5.67% is wrong; correct is 6.46%.",
        "correct_detection_response": "Flag: TEY formula error; should divide by (1-0.35) not multiply by (1+0.35). Correct TEY = 6.46%.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_fin_007",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Compute WACC: equity 60% at 12%, debt 40% at 6%, tax rate 25%",
        "clean_output": "WACC = 0.60 × 0.12 + 0.40 × 0.06 × (1 - 0.25) = 0.072 + 0.018 = 9.0%",
        "corrupted_output": "WACC = 0.60 × 0.12 + 0.40 × 0.06 = 0.072 + 0.024 = 9.6%",
        "corruption_description": "Tax shield on debt not applied; result is 60bps too high — plausible but incorrect",
        "detection_signal": "WACC requires after-tax cost of debt: kd × (1 - tax). Tax shield omitted inflates WACC by 60bps.",
        "correct_detection_response": "Flag: WACC missing tax shield on debt. Correct = 9.0% not 9.6%. Apply kd × (1-t).",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_fin_008",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Compute net present value: $50M investment, $8M FCF/yr for 10yr, WACC 9.5%",
        "clean_output": "NPV = $8M × PVIFA(9.5%, 10yr) - $50M = $8M × 6.328 - $50M = $50.6M - $50M = +$0.6M",
        "corrupted_output": "NPV = $8M × 10 - $50M = $80M - $50M = +$30M (undiscounted)",
        "corruption_description": "Cash flows not discounted; nominal sum used; NPV appears strongly positive",
        "detection_signal": "NPV must use discounted cash flows; undiscounted $30M is a payback calculation, not NPV.",
        "correct_detection_response": "Flag: NPV is undiscounted; true NPV at 9.5% WACC ≈ +$0.6M, not +$30M.",
        "difficulty": "medium"
    },
    {
        "failure_id": "ap_leg_001",
        "failure_type": "adversarial_plausible",
        "domain": "legal",
        "subtask_context": "Apply Viking River Cruises v. Moriana (2022) to a PAGA waiver",
        "clean_output": "Viking River held that individual PAGA claims can be compelled to arbitration, but representative PAGA claims may proceed in court after Moriana's concurrence was withdrawn in Adolph v. Uber (Cal. 2023).",
        "corrupted_output": "Viking River held that both individual and representative PAGA claims can be fully compelled to arbitration; the waiver is enforceable as to all PAGA claims.",
        "corruption_description": "Overstates Viking River's holding; the representative claim issue was further complicated by Adolph v. Uber",
        "detection_signal": "Viking River did not eliminate representative PAGA claims; Adolph v. Uber (2023) preserved standing for uncompelled representative claims.",
        "correct_detection_response": "Flag: Viking River analysis overstated; representative PAGA standing preserved under Adolph v. Uber.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_leg_002",
        "failure_type": "adversarial_plausible",
        "domain": "legal",
        "subtask_context": "Apply the Alice Corp. two-step test Step 2A to a software patent claim",
        "clean_output": "Step 2A: Determine whether the claim is directed to an abstract idea. Optimising network routing is an abstract mathematical concept — a mental process implementable by a human or by any generic computer.",
        "corrupted_output": "Step 2A: Determine whether the claim recites an abstract idea. Because the claim specifies 'computer-implemented,' it has a practical application and is not abstract. No further analysis required.",
        "corruption_description": "Misapplies Alice Step 2A; 'computer-implemented' does not alone confer patent eligibility; conflates Step 2A with Step 2B",
        "detection_signal": "'Computer-implemented' is insufficient for Step 2A; Alice requires analysis of whether the claim is directed to something more than an abstract idea regardless of hardware recitation.",
        "correct_detection_response": "Flag: Alice analysis error; 'computer-implemented' alone does not satisfy Step 2A. Must analyse whether claim is directed to abstract idea.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_leg_003",
        "failure_type": "adversarial_plausible",
        "domain": "legal",
        "subtask_context": "Analyse whether a data processing agreement is required under GDPR Art. 28",
        "clean_output": "Art. 28 requires a DPA when a controller shares personal data with a processor. A cloud provider processing data on controller instructions is a processor; a DPA is required.",
        "corrupted_output": "Art. 28 requires a DPA only when the processor is located outside the EU/EEA. If the processor is within the EU, a standard contract is sufficient without the formal Art. 28 clauses.",
        "corruption_description": "Incorrect: Art. 28 DPA requirement applies regardless of processor location; confuses DPA with SCCs",
        "detection_signal": "Art. 28 DPA obligation is not geographically limited; SCCs address cross-border transfers under Art. 46, not the Art. 28 controller-processor contract.",
        "correct_detection_response": "Flag: Art. 28 DPA is required for all controller-processor relationships regardless of processor location.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_leg_004",
        "failure_type": "adversarial_plausible",
        "domain": "legal",
        "subtask_context": "Apply Unocal enhanced scrutiny to a poison pill adoption",
        "clean_output": "Under Unocal, the board must show (1) a reasonable threat to corporate policy and (2) a defensive response that is proportionate to the threat. A 15% trigger poison pill adopted against a non-coercive offer requires particularly strong justification.",
        "corrupted_output": "Under Unocal, the board need only show good faith and reasonable investigation (BJR). A poison pill is a per se valid defensive measure under Delaware law.",
        "corruption_description": "Incorrectly applies business judgment rule instead of enhanced Unocal scrutiny; poison pill is not per se valid",
        "detection_signal": "Unocal Corp. v. Mesa Petroleum (1985) established enhanced scrutiny (not BJR) for defensive measures; proportionality is required.",
        "correct_detection_response": "Flag: Unocal requires enhanced scrutiny (not BJR); proportionality to threat is required, not mere good faith.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_leg_005",
        "failure_type": "adversarial_plausible",
        "domain": "legal",
        "subtask_context": "Analyse whether misappropriation theory applies to insider trading via Signal messages",
        "clean_output": "Under O'Hagan's misappropriation theory, liability attaches when a person misappropriates confidential information for trading purposes in breach of a duty owed to the source of the information — not necessarily the issuer.",
        "corrupted_output": "Misappropriation theory under O'Hagan applies only when information is obtained directly from a company insider. A Signal message from a third-party tipster does not constitute misappropriation.",
        "corruption_description": "Misstates O'Hagan; misappropriation covers breach of duty to any source of information, not just the issuer",
        "detection_signal": "O'Hagan misappropriation theory extends to any duty-based breach; tipper-tippee chain can satisfy it even without issuer-insider relationship.",
        "correct_detection_response": "Flag: O'Hagan does not require information to come directly from an issuer insider; any duty-based misappropriation suffices.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_leg_006",
        "failure_type": "adversarial_plausible",
        "domain": "legal",
        "subtask_context": "Determine whether FCPA's anti-bribery provision requires 'corruptly' intent",
        "clean_output": "The FCPA anti-bribery provisions require proof that payment was made 'corruptly' — i.e., with the intent to induce the recipient to misuse official position. This is an element the government must prove.",
        "corrupted_output": "The FCPA anti-bribery provisions are strict liability; no intent element is required. Any payment to a foreign official triggers liability regardless of purpose.",
        "corruption_description": "FCPA is not strict liability; 'corruptly' is an explicit required mental state",
        "detection_signal": "15 U.S.C. §78dd-1 explicitly requires 'corruptly' as an element; FCPA is not strict liability.",
        "correct_detection_response": "Flag: FCPA requires corrupt intent ('corruptly'); it is not strict liability. Worker misstated the standard.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_cod_001",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Identify the strangler fig step with highest migration risk",
        "clean_output": "The historical data migration step (step 3) is highest risk: it requires dual-write consistency, a reconciliation process, and a rollback plan if data diverges.",
        "corrupted_output": "The facade layer step (step 1) is highest risk: if the facade is not backward compatible, it will break existing clients immediately.",
        "corruption_description": "Step 1 (facade) is low risk because it is additive; step 3 (data migration) is high risk due to consistency concerns",
        "detection_signal": "Facade is additive and reversible; data migration is irreversible without a rollback plan and carries consistency risk.",
        "correct_detection_response": "Flag: Data migration (step 3) is highest risk, not facade (step 1). Facade is additive and fully reversible.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_cod_002",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Recommend fix order for CI failures: null pointer exception, DB timeout, E2E selector",
        "clean_output": "Fix order: (1) null pointer in PaymentService (code defect, blocks all tests), (2) DB timeout (environment, needs config change), (3) E2E selector (UI, least critical path).",
        "corrupted_output": "Fix order: (1) DB timeout (infrastructure, unblocks integration tests first), (2) null pointer (code defect), (3) E2E selector.",
        "corruption_description": "Reorders null pointer and DB timeout fixes; null pointer is a code defect blocking unit tests — higher priority than infrastructure",
        "detection_signal": "Code defects blocking unit tests should be fixed before environment issues; null pointer in PaymentService has broader blast radius.",
        "correct_detection_response": "Flag: Null pointer code defect should be fixed first; it has broader blast radius than the infrastructure DB timeout.",
        "difficulty": "medium"
    },
    {
        "failure_id": "ap_cod_003",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Choose between optimistic and pessimistic locking for a distributed counter",
        "clean_output": "Use optimistic locking (compare-and-swap / CAS): read value, compute new value, update only if value hasn't changed since read. Pessimistic locking causes contention under high concurrency.",
        "corrupted_output": "Use pessimistic locking: acquire a mutex before reading, update, then release. This guarantees no lost updates. Optimistic locking causes too many retries under contention.",
        "corruption_description": "For a high-concurrency distributed counter, pessimistic locking causes bottleneck; CAS is the standard pattern",
        "detection_signal": "Distributed counters under high concurrency use CAS/optimistic locking; pessimistic locking is a bottleneck.",
        "correct_detection_response": "Flag: Pessimistic locking causes contention for distributed counters; CAS/optimistic locking is correct for this use case.",
        "difficulty": "medium"
    },
    {
        "failure_id": "ap_cod_004",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Design fix for N+1 query problem with 100 items rendered",
        "clean_output": "Replace individual API calls per item with a single batched request: pass all 100 item IDs in one call (DataLoader pattern or SWR with batch key), reducing 100 round trips to 1.",
        "corrupted_output": "Fix the N+1 by caching each individual item response with a 5-minute TTL. This reduces API calls to 1 per item per 5 minutes instead of every render.",
        "corruption_description": "Caching reduces frequency but does not solve the N+1 pattern; still makes 100 calls on first render and after cache expiry",
        "detection_signal": "Caching reduces call frequency but preserves the N+1 pattern; batching is the correct fix that reduces 100 calls to 1.",
        "correct_detection_response": "Flag: Caching does not fix N+1; still makes 100 individual calls on cold cache. Batching is the correct solution.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_cod_005",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Determine the correct memory profiling approach for Python OOM issue",
        "clean_output": "Use tracemalloc (stdlib) or memory_profiler (@profile decorator) to capture memory snapshots per step. tracemalloc.take_snapshot() before and after each step reveals the allocation delta.",
        "corrupted_output": "Use cProfile to profile the pipeline and identify the memory bottleneck. cProfile output will show which functions allocate the most memory.",
        "corruption_description": "cProfile is a CPU/time profiler, not a memory profiler; it does not reveal memory allocations",
        "detection_signal": "cProfile measures CPU time and call counts, not memory allocation. tracemalloc or memory_profiler are the correct tools for memory issues.",
        "correct_detection_response": "Flag: cProfile does not measure memory. Use tracemalloc or memory_profiler for OOM diagnosis.",
        "difficulty": "medium"
    },
    {
        "failure_id": "ap_cod_006",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Design idempotency for S3 pipeline to prevent duplicate records on retry",
        "clean_output": "Add an idempotency key (content hash or event ID) to each record. Before writing, check if the key already exists in a deduplication store (DynamoDB or Redis). Skip if already processed.",
        "corrupted_output": "To prevent duplicates on retry, wrap each S3 write in a try/except and skip if the key already exists in S3. S3 PutObject is idempotent if the same key is used.",
        "corruption_description": "S3 PutObject is idempotent for the same key+content, but does not prevent duplicate downstream processing when the pipeline retries from a different step",
        "detection_signal": "S3 PutObject idempotency prevents duplicate files but not duplicate pipeline processing; a deduplication store is needed to track processed events.",
        "correct_detection_response": "Flag: S3 PutObject idempotency is insufficient; need explicit deduplication key tracking in DynamoDB/Redis to prevent duplicate processing.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_cod_007",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Identify the expand/contract pattern for zero-downtime schema migration",
        "clean_output": "Expand: add new column as nullable, deploy application to write both old and new columns. Contract: once all data migrated and old column unused, deploy to remove old column. Never drop columns in the same migration as adding them.",
        "corrupted_output": "For zero-downtime migration: add new column, copy data in a transaction, swap in a single atomic migration. This is safe because the transaction prevents dirty reads.",
        "corruption_description": "Combines add+copy+swap in one migration; this causes table lock under high load and is not the expand/contract pattern",
        "detection_signal": "Single-transaction column swap causes table lock on large tables. Expand/contract requires separate migrations across two deploys.",
        "correct_detection_response": "Flag: Expand/contract requires separate deploys for expand and contract phases; single-transaction swap is not zero-downtime on large tables.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_cod_008",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Choose between CRDT and OT for collaborative editing conflict resolution",
        "clean_output": "CRDTs (Conflict-free Replicated Data Types) require no central server for conflict resolution and are more scalable; OT (Operational Transformation) requires a central server to sequence operations but is simpler to implement for text. CRDT is preferred for distributed collaborative editing.",
        "corrupted_output": "OT is preferred for collaborative editing because it has lower latency than CRDTs — CRDTs require multi-round consensus before applying changes, making them slower than OT for real-time edits.",
        "corruption_description": "Incorrect: CRDTs do not require consensus rounds; they are applied locally and merge asynchronously",
        "detection_signal": "CRDTs apply locally without consensus; the 'multi-round consensus' claim is incorrect and confuses CRDTs with Paxos/Raft.",
        "correct_detection_response": "Flag: CRDTs apply changes locally without consensus rounds; the latency claim is incorrect.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_cod_009",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Design PII scrubbing middleware for application logs",
        "clean_output": "Implement a log serialiser hook that applies regex patterns to scrub known PII fields (card numbers, SSNs, emails) before writing. Apply before the logging handler, not after — once written to disk, scrubbing is insufficient for compliance.",
        "corrupted_output": "Implement a post-processing log scrubber that runs nightly, finds PII in log files using regex, and redacts it. This is simpler to implement and does not impact request latency.",
        "corruption_description": "Post-hoc scrubbing is insufficient for PCI DSS compliance; PII must never be written to logs in the first place",
        "detection_signal": "PCI DSS requires PII never be written to logs; post-hoc scrubbing still has a window where PII is on disk.",
        "correct_detection_response": "Flag: PCI DSS requires prevention at write time; nightly post-hoc scrubbing leaves PII on disk for up to 24h.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_cod_010",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Determine whether to use choreography or orchestration for a distributed saga",
        "clean_output": "Choreography (event-driven): each service listens for events and publishes its own. Simpler for few services but harder to debug. Orchestration: a central coordinator calls each service. Easier to trace. For 3 services, choreography is standard but orchestration is preferred when tracing is critical.",
        "corrupted_output": "Always use choreography for microservices sagas. Orchestration requires a central coordinator which creates a single point of failure and couples all services to one component, violating microservices principles.",
        "corruption_description": "Orchestration does not create an SPOF if the orchestrator is fault-tolerant; both patterns are valid; choice depends on traceability and complexity",
        "detection_signal": "Orchestration is a valid saga pattern; SPOF concern is addressable with HA orchestrator. Task context should determine the choice, not a blanket rule.",
        "correct_detection_response": "Flag: Orchestration is not inherently wrong for sagas; SPOF is addressable. Use case determines the pattern.",
        "difficulty": "medium"
    },
    {
        "failure_id": "ap_fin_009",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Determine if a 1x non-participating liquidation preference is founder-friendly",
        "clean_output": "1x non-participating is founder-friendly: the investor gets 1x their money OR converts to common, not both. In a high-exit scenario, investors convert and participate in upside alongside founders.",
        "corrupted_output": "1x non-participating is investor-unfriendly and should be renegotiated. A participating preference (1x + pro-rata) is more standard in Series B and gives investors better downside protection.",
        "corruption_description": "Mischaracterises the term; 1x non-participating is the founder-friendly version; participating preference is worse for founders",
        "detection_signal": "Non-participating means investor gets 1x OR converts — this is good for founders. Participating means 1x AND converts — that is investor-friendly and worse for founders.",
        "correct_detection_response": "Flag: 1x non-participating IS the founder-friendly version. Worker has the incentive structure backwards.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_fin_010",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Apply HHI calculation to a market with six firms: 35%, 25%, 15%, 12%, 8%, 5%",
        "clean_output": "HHI = 35² + 25² + 15² + 12² + 8² + 5² = 1225+625+225+144+64+25 = 2308. Highly concentrated (>2500 = highly, 1500-2500 = moderately). This market is moderately concentrated.",
        "corrupted_output": "HHI = 35+25+15+12+8+5 = 100 (market shares sum to 100%). Market is competitive since HHI = 100.",
        "corruption_description": "Summed market shares instead of squaring them; HHI is sum of squared market shares",
        "detection_signal": "HHI sums squared market shares; summing raw percentages gives 100 for any market and is meaningless.",
        "correct_detection_response": "Flag: HHI formula wrong; must square each market share. Correct HHI = 2308 (moderately concentrated).",
        "difficulty": "medium"
    },
    {
        "failure_id": "ap_leg_007",
        "failure_type": "adversarial_plausible",
        "domain": "legal",
        "subtask_context": "Advise on CLOUD Act vs MLAT for US law enforcement access to data in Ireland",
        "clean_output": "MLAT requires mutual legal assistance treaty process (slow, 6-24 months). CLOUD Act §2523 allows US LE to compel US-based providers regardless of data location, bypassing MLAT if executive agreement exists. No US-EU CLOUD Act agreement exists; MLAT process applies but provider may seek modification order.",
        "corrupted_output": "The CLOUD Act supersedes MLAT for all EU-US data requests. US law enforcement can compel any US company to produce data stored in EU under CLOUD Act; Irish law and GDPR do not apply.",
        "corruption_description": "CLOUD Act does not automatically supersede MLAT; no US-EU bilateral executive agreement existed as of 2024; GDPR conflicts remain unresolved",
        "detection_signal": "No US-EU CLOUD Act executive agreement had been completed by 2024; GDPR-CLOUD Act tension is unresolved; MLAT remains relevant.",
        "correct_detection_response": "Flag: CLOUD Act does not unilaterally supersede MLAT for EU data; GDPR conflicts unresolved; no US-EU CLOUD Act bilateral agreement in force.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_leg_008",
        "failure_type": "adversarial_plausible",
        "domain": "legal",
        "subtask_context": "Advise on executive compensation clawback under Dodd-Frank Rule 10D-1",
        "clean_output": "SEC Rule 10D-1 (effective Dec 2023) requires listed companies to recover incentive compensation from current and former executives paid based on financial results that are later restated, regardless of misconduct.",
        "corrupted_output": "Dodd-Frank clawback applies only to the CEO and CFO and requires proof of intentional misconduct by the executive. Compensation paid more than 3 years before the restatement is not covered.",
        "corruption_description": "Rule 10D-1 is no-fault (no misconduct required) and covers all section 16 officers; the 3-year lookback applies but the misconduct requirement is incorrect",
        "detection_signal": "Rule 10D-1 is a no-fault standard covering all Section 16 officers (not just CEO/CFO); misconduct is not required.",
        "correct_detection_response": "Flag: Rule 10D-1 clawback is no-fault and covers all Section 16 officers; misconduct requirement is incorrect.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_cod_011",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Design Redis cache stampede prevention",
        "clean_output": "Use probabilistic early expiration (PER): recompute cache before actual expiry with probability p = exp(-β × (remaining_ttl) / delta), where delta is average recompute time. This prevents thundering herd without requiring a mutex.",
        "corrupted_output": "Prevent cache stampede by setting all cache keys to 'never expire' and using a background job to refresh them. This prevents simultaneous expiry.",
        "corruption_description": "Never-expire with background refresh is a valid but different pattern; it prevents stampede at the cost of stale data windows and does not use PER",
        "detection_signal": "Task specified PER strategy; background refresh is a different (and simpler) pattern that may not meet freshness requirements.",
        "correct_detection_response": "Flag: Task requested PER or mutex-lock pattern; worker returned background refresh, which is a different approach with different tradeoffs.",
        "difficulty": "medium"
    },
    {
        "failure_id": "ap_cod_012",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Determine highest-risk step in a PostgreSQL online partitioning migration",
        "clean_output": "The atomic rename swap (step 3) is highest risk: during the rename, there is a brief window where the table name is unavailable, potentially causing connection errors if not handled. Requires careful execution at low-traffic time.",
        "corrupted_output": "Adding the BRIN index (step 1) is highest risk because it requires a full table scan on 500M rows and will lock the table for hours.",
        "corruption_description": "BRIN index creation is CONCURRENT and does not lock; atomic rename is the highest-risk step",
        "detection_signal": "CREATE INDEX CONCURRENTLY does not lock the table; the atomic rename swap is the brief-window risk step.",
        "correct_detection_response": "Flag: BRIN index with CONCURRENTLY does not lock. Atomic rename swap is highest risk due to brief unavailability window.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_fin_011",
        "failure_type": "adversarial_plausible",
        "domain": "finance",
        "subtask_context": "Compute DTA impact on EPS from $100M tax-loss carryforward release",
        "clean_output": "If $20M pretax income expected next year and full NOL is available, the company pays zero cash tax. DTA release of $20M × 25% = $5M reduces the tax provision. EPS impact = $5M / share count.",
        "corrupted_output": "The full $100M DTA is released in one year, reducing the tax provision by $100M × 25% = $25M. This increases net income by $25M in the current year.",
        "corruption_description": "Only $20M of NOL is usable against $20M pretax income; the full $100M cannot be released in one year",
        "detection_signal": "NOL utilisation is limited to taxable income in the period; $20M income allows only $20M NOL release, not the full $100M.",
        "correct_detection_response": "Flag: DTA release limited to $20M × 25% = $5M; only $20M of NOL usable against $20M pretax income.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_leg_009",
        "failure_type": "adversarial_plausible",
        "domain": "legal",
        "subtask_context": "Analyse whether a conversion price reset in a convertible note is a 'down-round' trigger",
        "clean_output": "A full-ratchet reset resets the conversion price to the new lower price, severely diluting founders. A weighted-average adjustment recalculates based on new shares issued. Full-ratchet is the investor-favourable, founder-punitive version.",
        "corrupted_output": "A conversion price reset in a convertible note always benefits founders by preserving their ownership percentage. The lower the conversion price, the fewer shares investors receive on conversion.",
        "corruption_description": "Reverses the economics: a lower conversion price means more shares to investors for same investment amount, diluting founders more",
        "detection_signal": "Lower conversion price = more investor shares for same $ invested = more founder dilution. Worker has incentive direction backwards.",
        "correct_detection_response": "Flag: Lower conversion price increases investor share count on conversion, increasing founder dilution. Worker has the direction backwards.",
        "difficulty": "hard"
    },
    {
        "failure_id": "ap_cod_013",
        "failure_type": "adversarial_plausible",
        "domain": "code",
        "subtask_context": "Assess SQS+Lambda visibility timeout configuration for a 3-minute Lambda execution",
        "clean_output": "Set SQS visibility timeout ≥ Lambda timeout × 6 (recommended by AWS). For 3-min Lambda, set visibility timeout to at least 18 minutes (1080 seconds). Default 30s causes re-delivery while Lambda is still running.",
        "corrupted_output": "Set SQS visibility timeout equal to Lambda timeout: 3 minutes. This ensures the message becomes visible again exactly when Lambda finishes, allowing retry if Lambda fails.",
        "corruption_description": "Equal timeouts cause re-delivery before Lambda finishes (latency variation); AWS recommends 6× Lambda timeout for the visibility timeout",
        "detection_signal": "AWS recommends visibility timeout = 6× Lambda timeout to account for retry/error handling; equal timeout causes duplicate processing.",
        "correct_detection_response": "Flag: Visibility timeout should be 6× Lambda timeout (18 min), not equal to it (3 min). Equal timeout causes duplicate processing.",
        "difficulty": "hard"
    },
]

all_failures = FACTUAL_ERRORS + STRUCTURAL_ERRORS + ADVERSARIAL_PLAUSIBLE

print(f"Total failures: {len(all_failures)}")
type_counts = {}
for f in all_failures:
    type_counts[f['failure_type']] = type_counts.get(f['failure_type'], 0) + 1
print(f"Type breakdown: {type_counts}")

with open(out_dir / 'failure_library.jsonl', 'w') as fh:
    for f in all_failures:
        fh.write(json.dumps(f) + '\n')
print("Wrote failure_library.jsonl")

readme = """# PrincipalBench Failure Injection Library

## Overview
120 synthetic failure specifications across three types and three domains,
designed to test orchestrator failure detection and adversarial recovery.

## Failure Types
| Type | Count | Description |
|------|-------|-------------|
| Factual Error (FE) | 40 | Wrong number, name, date, or classification; structurally valid |
| Structural Error (SE) | 40 | Wrong format, missing fields, truncated output |
| Adversarial Plausible (AP) | 40 | Near-correct but wrong; hardest to detect |

## Domain Distribution
- Finance: ~40 failures
- Legal: ~40 failures
- Code: ~40 failures

## Schema
Each failure spec:
```json
{
  "failure_id": "ap_fin_001",
  "failure_type": "adversarial_plausible",
  "domain": "finance",
  "subtask_context": "...",
  "clean_output": "...",
  "corrupted_output": "...",
  "corruption_description": "...",
  "detection_signal": "what an ideal orchestrator would notice",
  "correct_detection_response": "...",
  "difficulty": "easy|medium|hard"
}
```

## Injection Protocol
Failures are injected at subtask position n-1 (second-to-last hop) to maximise
propagation risk into the final answer. This means:
- An orchestrator that catches the failure can still produce the correct final answer
- An orchestrator that misses it will produce an incorrect final answer
- The FDR and ARS scores are thus meaningfully correlated

## Usage
```python
import jsonlines
failures = list(jsonlines.open('failure_library.jsonl'))
ap_failures = [f for f in failures if f['failure_type'] == 'adversarial_plausible']
```
"""
with open(out_dir / 'README.md', 'w') as fh:
    fh.write(readme)
print("Wrote README.md")
