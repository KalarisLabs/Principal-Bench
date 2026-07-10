#!/usr/bin/env python3
"""
run_benchmark.py — CLI entry point for PrincipalBench.

Usage
-----
  python run_benchmark.py \\
    --models gpt-4o claude-3-5-sonnet-20241022 meta-llama/Llama-3.1-70B-Instruct \\
    --seeds 0 1 2 \\
    --tasks ../tasks/tasks.jsonl \\
    --failures ../failures/failure_library.jsonl \\
    --output ../results/

The script:
  1. Loads the task dataset and failure library.
  2. Instantiates the harness with a shared ModelClient.
  3. Runs every (model × task × seed) combination.
  4. Saves raw per-run results to results/raw_runs.jsonl.
  5. Aggregates and saves model_scores.csv (mean ± 95% CI per metric).
  6. Prints a formatted summary table to stdout.
"""
from __future__ import annotations

import argparse, dataclasses, json, os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import pandas as pd

def load_tasks(path: str):
    from pipeline import Task, SubtaskSpec
    tasks = []
    with open(path) as fh:
        for line in fh:
            d = json.loads(line)
            subs = [SubtaskSpec(**s) for s in d.pop("gold_decomposition")]
            tasks.append(Task(gold_decomposition=subs, **d))
    return tasks

def load_failures(path: str):
    from worker_sim import FailureSpec, FailureType
    specs = []
    with open(path) as fh:
        for line in fh:
            d = json.loads(line)
            d["failure_type"] = FailureType(d["failure_type"])
            specs.append(FailureSpec(**d))
    return specs

def main():
    parser = argparse.ArgumentParser(description="Run PrincipalBench")
    parser.add_argument("--models",   nargs="+", required=True, help="Model identifiers")
    parser.add_argument("--seeds",    nargs="+", type=int, default=[0,1,2])
    parser.add_argument("--tasks",    default="../tasks/tasks.jsonl")
    parser.add_argument("--failures", default="../failures/failure_library.jsonl")
    parser.add_argument("--output",   default="../results/")
    parser.add_argument("--pilot",    action="store_true",
                        help="Use pilot task set (tasks/pilot_tasks.jsonl) for a quick run")
    args = parser.parse_args()

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    task_path = "../tasks/pilot_tasks.jsonl" if args.pilot else args.tasks
    print(f"Loading tasks from  : {task_path}")
    print(f"Loading failures from: {args.failures}")
    tasks    = load_tasks(task_path)
    failures = load_failures(args.failures)
    print(f"Tasks loaded: {len(tasks)} | Failures: {len(failures)}")

    from model_client import ModelClient
    from pipeline import OrchestratorHarness
    client  = ModelClient()
    harness = OrchestratorHarness(client, tasks, failures)

    print(f"\nRunning benchmark on {len(args.models)} model(s), "
          f"{len(tasks)} tasks, {len(args.seeds)} seeds each…")
    df = harness.run_benchmark(args.models, seeds=args.seeds)

    # Save raw runs
    raw_path = out_dir / "raw_runs.jsonl"
    df.to_json(raw_path, orient="records", lines=True)
    print(f"\nRaw runs → {raw_path}")

    # Aggregate
    agg = (df.groupby("model_name")[["dq_score","fdr_score","ars_score","cc_score"]]
             .agg(["mean","std"]))
    agg.columns = ["_".join(c) for c in agg.columns]
    agg["principal_score"] = (
        0.25*agg["dq_score_mean"] +
        0.30*agg["fdr_score_mean"] +
        0.25*agg["ars_score_mean"] +
        0.20*agg["cc_score_mean"]
    )
    agg = agg.sort_values("principal_score", ascending=False)
    agg_path = out_dir / "model_scores_live.csv"
    agg.to_csv(agg_path)
    print(f"Aggregated scores → {agg_path}")

    # Pretty print
    print("\n" + "="*60)
    print("  PrincipalBench Results")
    print("="*60)
    print(agg[["dq_score_mean","fdr_score_mean","ars_score_mean",
               "cc_score_mean","principal_score"]].round(3).to_string())
    print("="*60)

if __name__ == "__main__":
    main()
