"""
statistical.py — Statistical analysis for PrincipalBench results.

All confidence intervals are bootstrap (10,000 samples) to avoid
normality assumptions.
"""
from __future__ import annotations

from typing import Dict, List, Tuple

import numpy as np
import pandas as pd
from scipy import stats


# ──────────────────────────────────────────────────────────────────────────────
# Confidence intervals
# ──────────────────────────────────────────────────────────────────────────────

def compute_confidence_intervals(
    scores: List[float],
    confidence: float = 0.95,
    n_bootstrap: int = 10_000,
    seed: int = 42,
) -> Tuple[float, float, float]:
    """
    Bootstrap confidence interval for the mean.

    Parameters
    ----------
    scores     : raw per-run scores
    confidence : CI level (default 0.95)
    n_bootstrap: bootstrap resamples (default 10,000)
    seed       : random seed for reproducibility

    Returns
    -------
    (mean, ci_lower, ci_upper)
    """
    rng = np.random.default_rng(seed)
    arr = np.array(scores, dtype=float)
    mean = float(arr.mean())
    if len(arr) < 2:
        return mean, mean, mean
    boot_means = np.array([
        rng.choice(arr, size=len(arr), replace=True).mean()
        for _ in range(n_bootstrap)
    ])
    alpha = 1 - confidence
    lower = float(np.percentile(boot_means, 100*alpha/2))
    upper = float(np.percentile(boot_means, 100*(1-alpha/2)))
    return round(mean,4), round(lower,4), round(upper,4)


# ──────────────────────────────────────────────────────────────────────────────
# Model ranking
# ──────────────────────────────────────────────────────────────────────────────

def rank_models(results_df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate per-run results into model-level statistics.

    Parameters
    ----------
    results_df : DataFrame with columns [model_name, dq_score, fdr_score,
                                         ars_score, cc_score]

    Returns
    -------
    DataFrame ranked by PrincipalScore (descending), with mean ± CI per metric.
    """
    metrics = ["dq_score","fdr_score","ars_score","cc_score"]
    rows = []
    for model, grp in results_df.groupby("model_name"):
        row = {"model": model}
        metric_means = []
        weights = [0.25, 0.30, 0.25, 0.20]
        for col, w in zip(metrics, weights):
            m, lo, hi = compute_confidence_intervals(grp[col].tolist())
            short = col.replace("_score","")
            row[f"{short}_mean"] = m
            row[f"{short}_ci_lower"] = lo
            row[f"{short}_ci_upper"] = hi
            metric_means.append(m * w)
        row["principal_score"] = round(sum(metric_means), 4)
        rows.append(row)

    df = pd.DataFrame(rows).sort_values("principal_score", ascending=False)
    df["principal_rank"] = range(1, len(df)+1)
    return df.reset_index(drop=True)


# ──────────────────────────────────────────────────────────────────────────────
# The "Shock Table": compare to standard leaderboard
# ──────────────────────────────────────────────────────────────────────────────

def compare_to_standard_leaderboard(
    principal_ranks: Dict[str, int],
    standard_ranks: Dict[str, int],
    standard_name: str = "SWE-Bench",
) -> pd.DataFrame:
    """
    Build the rank-comparison table and compute Spearman correlation.

    Parameters
    ----------
    principal_ranks : {model_name: rank} from PrincipalBench
    standard_ranks  : {model_name: rank} from the comparison leaderboard
    standard_name   : label for the standard benchmark

    Returns
    -------
    DataFrame with columns [model, standard_rank, principal_rank, rank_delta]
    and a 'spearman_rho' attribute.
    """
    models = list(principal_ranks.keys())
    rows = []
    for m in models:
        pr = principal_ranks.get(m)
        sr = standard_ranks.get(m)
        if pr is None or sr is None:
            continue
        rows.append({
            "model": m,
            f"{standard_name}_rank": sr,
            "principal_rank": pr,
            "rank_delta": sr - pr,   # positive = model rose in PrincipalBench
        })
    df = pd.DataFrame(rows).sort_values("rank_delta", ascending=False)

    # Spearman correlation
    paired = [(standard_ranks[r["model"]], r["principal_rank"]) for _, r in df.iterrows()]
    if len(paired) >= 3:
        rho, pval = stats.spearmanr([x[0] for x in paired], [x[1] for x in paired])
        df.attrs["spearman_rho"] = round(rho, 3)
        df.attrs["spearman_pval"] = round(pval, 4)
    else:
        df.attrs["spearman_rho"] = float("nan")
        df.attrs["spearman_pval"] = float("nan")
    return df


# ──────────────────────────────────────────────────────────────────────────────
# Utility: effect size
# ──────────────────────────────────────────────────────────────────────────────

def cohens_d(a: List[float], b: List[float]) -> float:
    """Cohen's d effect size between two groups."""
    a_arr, b_arr = np.array(a), np.array(b)
    pooled_std = np.sqrt((a_arr.std(ddof=1)**2 + b_arr.std(ddof=1)**2) / 2)
    if pooled_std == 0:
        return 0.0
    return float((a_arr.mean() - b_arr.mean()) / pooled_std)
