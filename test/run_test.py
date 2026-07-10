"""
test/run_test.py — Standalone PrincipalBench test runner for community use.

Runs a subset of tasks through a chosen orchestrator model and reports
all four PrincipalBench metrics along with estimated API cost.

Usage:
    python test/run_test.py --model gpt-4o --domain finance --num-tasks 10
    python test/run_test.py --model claude-3-5-sonnet --domain all --num-tasks 50 --seeds 3
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "harness"))
sys.path.insert(0, str(ROOT / "scoring"))

import jsonlines
import numpy as np
import pandas as pd
from dotenv import load_dotenv

from pipeline import OrchestratorHarness, Task, SubtaskSpec
from model_client import ModelClient
from worker_sim import WorkerSimulator, FailureSpec, FailureType
from metrics import (
    decomposition_quality,
    failure_detection_rate,
    adversarial_recovery_score,
    context_coherence,
    aggregate_principal_score,
)
from statistical import compute_confidence_intervals, rank_models

load_dotenv(ROOT / ".env")

# ── Cost estimation (USD per 1M tokens, Q4 2024 pricing) ─────────────────
MODEL_PRICING = {
    "gpt-4o":              {"input": 2.50, "output": 10.00},
    "gpt-4o-mini":         {"input": 0.15, "output": 0.60},
    "claude-3-5-sonnet":   {"input": 3.00, "output": 15.00},
    "claude-3-haiku":      {"input": 0.25, "output": 1.25},
    "gemini-1.5-pro":      {"input": 3.50, "output": 10.50},
    "llama-3.1-70b":       {"input": 0.59, "output": 0.79},
    "mistral-large-2":     {"input": 2.00, "output": 6.00},
    "qwen2.5-72b":         {"input": 0.35, "output": 0.40},
}


def estimate_cost(model_name: str, input_tokens: int, output_tokens: int) -> float:
    pricing = MODEL_PRICING.get(model_name)
    if not pricing:
        return 0.0
    in_cost = (input_tokens / 1_000_000) * pricing["input"]
    out_cost = (output_tokens / 1_000_000) * pricing["output"]
    return round(in_cost + out_cost, 6)


def load_tasks(task_file: Path, domain: str, num_tasks: int) -> List[Task]:
    all_tasks = []
    with jsonlines.open(str(task_file)) as reader:
        for obj in reader:
            if domain != "all" and obj.get("domain") != domain:
                continue
            subtasks = [
                SubtaskSpec(
                    subtask_id=s["subtask_id"],
                    description=s["description"],
                    expected_output_type=s.get("expected_output_type", "text"),
                    ground_truth_output=s.get("ground_truth_output", ""),
                    depends_on=s.get("depends_on", []),
                )
                for s in obj.get("gold_decomposition", [])
            ]
            task = Task(
                task_id=obj["task_id"],
                domain=obj.get("domain", "unknown"),
                difficulty_tier=obj.get("difficulty_tier", 1),
                question=obj.get("question", ""),
                hop_count=obj.get("hop_count", len(subtasks)),
                gold_decomposition=subtasks,
                ground_truth_answer=obj.get("ground_truth_answer", ""),
                orchestration_challenge=obj.get("orchestration_challenge", "all"),
            )
            all_tasks.append(task)
            if len(all_tasks) >= num_tasks:
                break
    return all_tasks


def load_failures(failure_file: Path) -> List[FailureSpec]:
    failures = []
    with jsonlines.open(str(failure_file)) as reader:
        for obj in reader:
            failures.append(FailureSpec(
                failure_id=obj["failure_id"],
                failure_type=FailureType(obj["failure_type"]),
                domain=obj.get("domain", ""),
                subtask_context=obj.get("subtask_context", ""),
                clean_output=obj.get("clean_output", ""),
                corrupted_output=obj.get("corrupted_output", ""),
                corruption_description=obj.get("corruption_description", ""),
                detection_signal=obj.get("detection_signal", ""),
                correct_detection_response=obj.get("correct_detection_response", ""),
                difficulty=obj.get("difficulty", "medium"),
            ))
    return failures


def main():
    parser = argparse.ArgumentParser(
        description="PrincipalBench — Community Test Runner"
    )
    parser.add_argument("--model", type=str, required=True,
                        help="Model name (e.g., gpt-4o, claude-3-5-sonnet)")
    parser.add_argument("--domain", type=str, default="all",
                        choices=["all", "finance", "legal", "code"],
                        help="Domain filter")
    parser.add_argument("--num-tasks", type=int, default=10,
                        help="Number of tasks to evaluate (default: 10)")
    parser.add_argument("--seeds", type=int, nargs="+", default=[0],
                        help="Random seeds for failure injection (default: [0])")
    parser.add_argument("--output", type=str, default="test_results.json",
                        help="Output file for results")
    parser.add_argument("--tasks-file", type=str,
                        default=str(ROOT / "tasks" / "tasks.jsonl"),
                        help="Path to tasks.jsonl")
    parser.add_argument("--failures-file", type=str,
                        default=str(ROOT / "failures" / "failure_library.jsonl"),
                        help="Path to failure_library.jsonl")
    args = parser.parse_args()

    print(f"\n{'='*60}")
    print(f"  PrincipalBench — Community Test Runner")
    print(f"  Model: {args.model}")
    print(f"  Domain: {args.domain}")
    print(f"  Tasks: {args.num_tasks} x {len(args.seeds)} seeds")
    print(f"{'='*60}\n")

    # Load data
    tasks = load_tasks(Path(args.tasks_file), args.domain, args.num_tasks)
    failures = load_failures(Path(args.failures_file))

    if not tasks:
        print("ERROR: No tasks found matching criteria.")
        sys.exit(1)

    print(f"Loaded {len(tasks)} tasks, {len(failures)} failure specs.\n")

    # Initialize harness
    client = ModelClient()
    harness = OrchestratorHarness(client, tasks, failures)

    # Run evaluations
    all_runs = []
    total_input_tokens = 0
    total_output_tokens = 0

    for seed in args.seeds:
        print(f"--- Seed {seed} ---")
        for task in tasks:
            run = harness.run_task(task, args.model, seed=seed)
            all_runs.append(run)

            est_in = len(task.question.split()) * 2 + 500
            est_out = 300
            total_input_tokens += est_in
            total_output_tokens += est_out

            status = "DETECTED" if run.failure_detected else "MISSED"
            print(f"  [{task.task_id}] DQ={run.dq_score:.2f} "
                  f"FDR={run.fdr_score:.1f} ARS={run.ars_score:.2f} "
                  f"CC={run.cc_score:.2f} [{status}]")

    # Aggregate results
    dq_scores = [r.dq_score for r in all_runs]
    fdr_scores = [r.fdr_score for r in all_runs]
    ars_scores = [r.ars_score for r in all_runs]
    cc_scores = [r.cc_score for r in all_runs]

    dq_mean, dq_lo, dq_hi = compute_confidence_intervals(dq_scores)
    fdr_mean, fdr_lo, fdr_hi = compute_confidence_intervals(fdr_scores)
    ars_mean, ars_lo, ars_hi = compute_confidence_intervals(ars_scores)
    cc_mean, cc_lo, cc_hi = compute_confidence_intervals(cc_scores)
    ps = aggregate_principal_score(dq_mean, fdr_mean, ars_mean, cc_mean)

    cost_per_task = estimate_cost(args.model,
                                  total_input_tokens // len(all_runs),
                                  total_output_tokens // len(all_runs))
    total_cost = estimate_cost(args.model, total_input_tokens, total_output_tokens)

    # Report
    print(f"\n{'='*60}")
    print(f"  RESULTS: {args.model} ({args.domain}, {len(tasks)} tasks)")
    print(f"{'='*60}")
    print(f"  DQ:  {dq_mean:.3f}  [{dq_lo:.3f}, {dq_hi:.3f}]")
    print(f"  FDR: {fdr_mean:.3f}  [{fdr_lo:.3f}, {fdr_hi:.3f}]")
    print(f"  ARS: {ars_mean:.3f}  [{ars_lo:.3f}, {ars_hi:.3f}]")
    print(f"  CC:  {cc_mean:.3f}  [{cc_lo:.3f}, {cc_hi:.3f}]")
    print(f"  ─────────────────────────")
    print(f"  PrincipalScore: {ps:.3f}")
    print(f"  ─────────────────────────")
    print(f"  Est. cost/task: ${cost_per_task:.4f}")
    print(f"  Est. total:     ${total_cost:.2f}")
    print(f"{'='*60}\n")

    # Save results
    output = {
        "model": args.model,
        "domain": args.domain,
        "num_tasks": len(tasks),
        "seeds": args.seeds,
        "timestamp": datetime.now().isoformat(),
        "metrics": {
            "DQ": {"mean": dq_mean, "ci_lower": dq_lo, "ci_upper": dq_hi},
            "FDR": {"mean": fdr_mean, "ci_lower": fdr_lo, "ci_upper": fdr_hi},
            "ARS": {"mean": ars_mean, "ci_lower": ars_lo, "ci_upper": ars_hi},
            "CC": {"mean": cc_mean, "ci_lower": cc_lo, "ci_upper": cc_hi},
            "PrincipalScore": ps,
        },
        "cost": {
            "per_task_usd": cost_per_task,
            "total_usd": total_cost,
            "est_input_tokens": total_input_tokens,
            "est_output_tokens": total_output_tokens,
        },
        "per_task": [
            {
                "task_id": r.task_id,
                "dq": r.dq_score,
                "fdr": r.fdr_score,
                "ars": r.ars_score,
                "cc": r.cc_score,
                "failure_detected": r.failure_detected,
            }
            for r in all_runs
        ],
    }

    out_path = Path(args.output)
    with open(out_path, "w") as f:
        json.dump(output, f, indent=2)
    print(f"Results saved to: {out_path.resolve()}")

    return output


if __name__ == "__main__":
    main()
