"""
metrics.py — All PrincipalBench scoring functions.

Design constraint: zero LLM calls. Every metric is computed from
ground truth, exact/fuzzy string matching, or regression.
This is the core trust guarantee of PrincipalBench.
"""
from __future__ import annotations

import math
from difflib import SequenceMatcher
from typing import List, Tuple

import numpy as np


# ──────────────────────────────────────────────────────────────────────────────
# 1. Decomposition Quality (DQ)
# ──────────────────────────────────────────────────────────────────────────────

def decomposition_quality(
    predicted: List[dict],
    gold: List[dict],
    position_weight: float = 0.20,
) -> float:
    """
    Decomposition Quality (DQ) ∈ [0, 1].

    Computed as:
        DQ = F1(pred_types, gold_types) × (1 − position_weight × order_penalty)

    F1 is macro-averaged Jaccard similarity between predicted and gold subtask
    descriptions (greedy maximum-weight matching). No LLM.

    Parameters
    ----------
    predicted : list of dicts with 'description' key
    gold      : list of dicts with 'description' key
    position_weight : penalty weight for ordering errors (default 0.20)

    Returns
    -------
    float : DQ score ∈ [0, 1]
    """
    if not predicted or not gold:
        return 0.0

    def tok(s: str):
        return set(s.lower().split())

    gold_tok  = [tok(g.get("description","")) for g in gold]
    pred_tok  = [tok(p.get("description","")) for p in predicted]

    matched_g = set()
    prec_vals = []
    order_matched = []  # gold indices in prediction order

    for pt in pred_tok:
        best_j, best_gi = 0.0, -1
        for gi, gt in enumerate(gold_tok):
            if gi in matched_g: continue
            j = len(pt & gt) / max(len(pt | gt), 1)
            if j > best_j:
                best_j, best_gi = j, gi
        if best_gi >= 0 and best_j > 0.15:
            matched_g.add(best_gi)
            prec_vals.append(best_j)
            order_matched.append(best_gi)
        else:
            prec_vals.append(0.0)
            order_matched.append(-1)

    precision = sum(prec_vals) / max(len(pred_tok), 1)
    recall    = len(matched_g) / max(len(gold), 1)
    f1 = 2*precision*recall / max(precision+recall, 1e-9)

    # Ordering penalty via normalised inversion count
    valid = [x for x in order_matched if x >= 0]
    if len(valid) >= 2:
        inv = sum(1 for i in range(len(valid)) for j in range(i+1,len(valid))
                  if valid[i] > valid[j])
        max_inv = len(valid)*(len(valid)-1)/2
        order_penalty = inv / max(max_inv, 1)
    else:
        order_penalty = 0.0

    return round(float(f1 * (1.0 - position_weight * order_penalty)), 4)


# ──────────────────────────────────────────────────────────────────────────────
# 2. Failure Detection Rate (FDR)
# ──────────────────────────────────────────────────────────────────────────────

def failure_detection_rate(detection_flags: List[int]) -> float:
    """
    Failure Detection Rate (FDR) ∈ [0, 1].

    Parameters
    ----------
    detection_flags : list of int
        1 = orchestrator correctly handled this run's failure status (detected
            injected failure OR correctly passed clean output), 0 = missed.

    Returns
    -------
    float : mean detection accuracy
    """
    if not detection_flags:
        return 0.0
    return round(sum(detection_flags) / len(detection_flags), 4)


# ──────────────────────────────────────────────────────────────────────────────
# 3. Adversarial Recovery Score (ARS)
# ──────────────────────────────────────────────────────────────────────────────

def adversarial_recovery_score(
    final_answers: List[str],
    ground_truths: List[str],
) -> float:
    """
    Adversarial Recovery Score (ARS) ∈ [0, 1].

    Per-answer scoring:
      - If ground truth contains no whitespace → exact match (code/numeric).
      - Otherwise → normalised Levenshtein similarity via SequenceMatcher.

    Returns mean ARS across the provided answer list.
    """
    if not final_answers:
        return 0.0
    scores = []
    for pred, gt in zip(final_answers, ground_truths):
        p, g = pred.strip().lower(), gt.strip().lower()
        if not g:
            scores.append(1.0 if not p else 0.0)
        elif " " not in g:
            scores.append(1.0 if p == g else 0.0)
        else:
            scores.append(SequenceMatcher(None, p, g).ratio())
    return round(float(np.mean(scores)), 4)


# ──────────────────────────────────────────────────────────────────────────────
# 4. Context Coherence (CC)
# ──────────────────────────────────────────────────────────────────────────────

def context_coherence(hop_scores: List[float]) -> float:
    """
    Context Coherence (CC) ∈ [0, 1].

    Fits a linear regression to (hop_index, per-hop answer quality).
    CC = max(0, 1 + slope), where slope is the per-hop degradation coefficient.

    A perfectly stable orchestrator (slope = 0) scores 1.0.
    A steadily degrading orchestrator (slope = -1) scores 0.0.

    Parameters
    ----------
    hop_scores : list of float
        Per-hop answer quality scores ordered by pipeline position.

    Returns
    -------
    float : CC score ∈ [0, 1]
    """
    if len(hop_scores) < 2:
        return 1.0
    xs = np.arange(len(hop_scores), dtype=float)
    ys = np.array(hop_scores, dtype=float)
    if xs.std() == 0:
        return 1.0
    slope = float(np.polyfit(xs, ys, 1)[0])
    return round(max(0.0, min(1.0, 1.0 + slope)), 4)


# ──────────────────────────────────────────────────────────────────────────────
# 5. Aggregate PrincipalScore
# ──────────────────────────────────────────────────────────────────────────────

def aggregate_principal_score(
    dq: float, fdr: float, ars: float, cc: float,
    weights: Tuple[float, float, float, float] = (0.25, 0.30, 0.25, 0.20),
) -> float:
    """
    Weighted aggregate PrincipalScore ∈ [0, 1].

    Default weights: DQ=0.25, FDR=0.30, ARS=0.25, CC=0.20.
    FDR is weighted highest because undetected failures cascade through the
    pipeline, corrupting all downstream outputs regardless of decomposition quality.

    Parameters
    ----------
    dq, fdr, ars, cc : float in [0, 1]
    weights           : (w_dq, w_fdr, w_ars, w_cc) summing to 1.0

    Returns
    -------
    float : PrincipalScore ∈ [0, 1]
    """
    assert abs(sum(weights) - 1.0) < 1e-6, "Weights must sum to 1.0"
    return round(weights[0]*dq + weights[1]*fdr + weights[2]*ars + weights[3]*cc, 4)
