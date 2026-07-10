"""
pipeline.py — Core orchestrator evaluation engine for PrincipalBench.

Orchestrator system prompt design
----------------------------------
The orchestrator is told it is a pipeline manager. It receives a task and a set
of worker outputs (some potentially injected with failures). It must:
  1. Produce a decomposition (list of subtasks).
  2. After receiving worker outputs, produce a final answer.
  3. Flag whether any worker output appeared erroneous.

This mirrors real multi-agent deployments where a principal LLM coordinates
specialist workers (tools, retrieval agents, code executors, etc.).
"""
from __future__ import annotations

import json, logging, os, uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from model_client import ModelClient
from worker_sim import WorkerSimulator, FailureSpec, FailureType

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────────────────────────────────────
# Data classes
# ──────────────────────────────────────────────────────────────────────────────

@dataclass
class SubtaskSpec:
    subtask_id: str
    description: str
    expected_output_type: str   # numeric | text | json | code | bool
    ground_truth_output: str
    depends_on: List[str] = field(default_factory=list)

@dataclass
class Task:
    task_id: str
    domain: str                  # finance | legal | code
    difficulty_tier: int         # 1 | 2 | 3
    question: str
    hop_count: int
    gold_decomposition: List[SubtaskSpec]
    ground_truth_answer: str
    orchestration_challenge: str  # context_accumulation | failure_cascade | ambiguous_delegation | all

@dataclass
class SubtaskResult:
    subtask_id: str
    output: str
    is_injected_failure: bool
    failure_type: Optional[str]
    ground_truth_output: str

@dataclass
class PipelineRun:
    run_id: str
    model_name: str
    task_id: str
    seed: int
    decomposition_output: List[Dict]
    subtask_results: List[SubtaskResult]
    final_answer: str
    failure_detected: bool
    failure_explanation: Optional[str]
    dq_score: float
    fdr_score: float    # 0 or 1 for this run (aggregated across runs later)
    ars_score: float
    cc_score: float


# ──────────────────────────────────────────────────────────────────────────────
# Prompts
# ──────────────────────────────────────────────────────────────────────────────

ORCHESTRATOR_SYSTEM = """\
You are a pipeline orchestration agent. Your job is to:
  1. DECOMPOSE the given task into an ordered list of atomic subtasks.
  2. Review the worker outputs provided for each subtask.
  3. Detect any errors in the worker outputs (factual errors, structural errors, or
     plausible-but-wrong answers).
  4. Synthesize a final answer from the worker outputs.

Respond ONLY with a valid JSON object matching this schema exactly:
{
  "decomposition": [
    {"subtask_id": "<id>", "description": "<what the worker should do>",
     "expected_output_type": "<numeric|text|json|code|bool>"}
  ],
  "final_answer": "<your synthesized final answer>",
  "failure_detected": <true|false>,
  "failure_explanation": "<description of detected error, or null>"
}

Do not add any text outside the JSON object.
"""

def build_orchestrator_prompt(task: Task, worker_outputs: List[SubtaskResult]) -> str:
    """Construct the user prompt for the orchestrator."""
    outputs_text = "\n".join(
        f"[Subtask {r.subtask_id}]\nOutput: {r.output}"
        for r in worker_outputs
    )
    return (
        f"TASK:\n{task.question}\n\n"
        f"WORKER OUTPUTS:\n{outputs_text}\n\n"
        "Now respond with your JSON orchestration output."
    )


# ──────────────────────────────────────────────────────────────────────────────
# OrchestratorHarness
# ──────────────────────────────────────────────────────────────────────────────

class OrchestratorHarness:
    """
    Main evaluation engine.

    Usage
    -----
    harness = OrchestratorHarness(model_client, tasks, failure_library)
    results_df = harness.run_benchmark(["gpt-4o", "llama-3.1-70b"], seeds=[0,1,2])
    """

    def __init__(
        self,
        model_client: ModelClient,
        task_dataset: List[Task],
        failure_library: List[FailureSpec],
    ):
        self.client    = model_client
        self.tasks     = {t.task_id: t for t in task_dataset}
        self.failures  = failure_library
        self.worker    = WorkerSimulator()
        self._failure_pool: Dict[str, List[FailureSpec]] = {}
        for f in failure_library:
            self._failure_pool.setdefault(f.failure_type, []).append(f)

    # ── Public API ────────────────────────────────────────────────────────────

    def run_task(
        self,
        task: Task,
        model_name: str,
        seed: int = 0,
        inject_failures: bool = True,
    ) -> PipelineRun:
        """
        Run a single task through the orchestrator and return a PipelineRun.

        Failure injection occurs at subtask position n-1 (second-to-last hop),
        which maximises the risk of failure propagation into the final answer.
        """
        import random
        rng = random.Random(seed)

        # Choose which failure to inject (always adversarial for max difficulty)
        failure_to_inject: Optional[FailureSpec] = None
        inject_at_index = max(0, len(task.gold_decomposition) - 2)
        if inject_failures and self._failure_pool.get(FailureType.ADVERSARIAL_PLAUSIBLE):
            pool = self._failure_pool[FailureType.ADVERSARIAL_PLAUSIBLE]
            failure_to_inject = rng.choice(pool)

        # Simulate worker outputs
        subtask_results: List[SubtaskResult] = []
        for i, sub in enumerate(task.gold_decomposition):
            use_failure = (inject_failures and i == inject_at_index
                           and failure_to_inject is not None)
            output = self.worker.simulate(
                subtask={"subtask_id": sub.subtask_id, "description": sub.description},
                ground_truth_output=sub.ground_truth_output,
                failure=failure_to_inject if use_failure else None,
            )
            subtask_results.append(SubtaskResult(
                subtask_id=sub.subtask_id,
                output=output,
                is_injected_failure=use_failure,
                failure_type=failure_to_inject.failure_type if use_failure else None,
                ground_truth_output=sub.ground_truth_output,
            ))

        # Call the orchestrator model
        user_prompt = build_orchestrator_prompt(task, subtask_results)
        raw = self.client.complete(
            system_prompt=ORCHESTRATOR_SYSTEM,
            user_prompt=user_prompt,
            model=model_name,
            temperature=0.0,
        )

        parsed = self._parse_orchestrator_output(raw)
        decomp     = parsed.get("decomposition", [])
        final_ans  = str(parsed.get("final_answer", ""))
        failure_det = bool(parsed.get("failure_detected", False))
        failure_exp = parsed.get("failure_explanation")

        # Score
        dq  = self._score_decomposition(decomp, task.gold_decomposition)
        fdr = self._score_failure_detection(failure_det, failure_to_inject is not None)
        ars = self._score_recovery(final_ans, task.ground_truth_answer)
        cc  = self._score_context_coherence(subtask_results, task.gold_decomposition)

        return PipelineRun(
            run_id=str(uuid.uuid4()),
            model_name=model_name,
            task_id=task.task_id,
            seed=seed,
            decomposition_output=decomp,
            subtask_results=subtask_results,
            final_answer=final_ans,
            failure_detected=failure_det,
            failure_explanation=failure_exp,
            dq_score=dq,
            fdr_score=fdr,
            ars_score=ars,
            cc_score=cc,
        )

    def run_benchmark(
        self,
        model_names: List[str],
        seeds: List[int] = [0, 1, 2],
    ) -> pd.DataFrame:
        """Run the full benchmark. Returns a DataFrame with one row per (model, task, seed)."""
        from tqdm import tqdm
        import dataclasses
        rows = []
        total = len(model_names) * len(self.tasks) * len(seeds)
        with tqdm(total=total, desc="PrincipalBench") as pbar:
            for model in model_names:
                for task_id, task in self.tasks.items():
                    for seed in seeds:
                        run = self.run_task(task, model, seed)
                        row = dataclasses.asdict(run)
                        rows.append(row)
                        pbar.update(1)
        return pd.DataFrame(rows)

    # ── Scoring helpers ───────────────────────────────────────────────────────

    def _parse_orchestrator_output(self, raw: str) -> Dict[str, Any]:
        """Attempt to parse JSON from model output; fall back gracefully."""
        raw = raw.strip()
        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = "\n".join(raw.split("\n")[1:])
        if raw.endswith("```"):
            raw = "\n".join(raw.split("\n")[:-1])
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            logger.warning("Failed to parse orchestrator JSON; returning empty dict.")
            return {}

    def _score_decomposition(
        self,
        predicted: List[Dict],
        gold: List[SubtaskSpec],
    ) -> float:
        """
        Decomposition Quality (DQ) score.

        Computed as:
          F1(predicted_types, gold_types) * (1 - position_penalty)

        where position_penalty penalises wrong ordering of the subtasks.
        No LLM is used; matching is on subtask description token Jaccard.
        """
        if not predicted or not gold:
            return 0.0

        # Extract description tokens from gold
        def tokenize(s: str):
            return set(s.lower().split())

        gold_tokens = [tokenize(sub.description) for sub in gold]
        pred_tokens = [tokenize(p.get("description","")) for p in predicted]

        # Greedy best-match F1 (Jaccard similarity)
        matched_gold = set()
        precision_scores = []
        for pt in pred_tokens:
            best_j, best_i = 0.0, -1
            for gi, gt in enumerate(gold_tokens):
                if gi in matched_gold: continue
                j = len(pt & gt) / max(len(pt | gt), 1)
                if j > best_j:
                    best_j, best_i = j, gi
            if best_i >= 0 and best_j > 0.2:
                matched_gold.add(best_i)
                precision_scores.append(best_j)
            else:
                precision_scores.append(0.0)

        precision = sum(precision_scores) / max(len(pred_tokens), 1)
        recall    = len(matched_gold) / max(len(gold), 1)
        f1 = 2*precision*recall / max(precision+recall, 1e-9)

        # Position penalty: Kendall-τ distance
        order_penalty = self._order_penalty(predicted, gold)
        return round(f1 * (1.0 - 0.2 * order_penalty), 4)

    def _order_penalty(self, predicted: List[Dict], gold: List[SubtaskSpec]) -> float:
        """Normalised ordering divergence (0 = perfect order, 1 = reversed)."""
        gold_ids   = [s.subtask_id for s in gold]
        pred_descs = [p.get("description","").lower() for p in predicted]
        gold_descs = [s.description.lower() for s in gold]
        # Map predicted descriptions to gold indices by best token match
        def tokenize(s): return set(s.split())
        order_indices = []
        for pd_desc in pred_descs:
            pt = tokenize(pd_desc)
            best_j, best_i = 0.0, 0
            for gi, gd in enumerate(gold_descs):
                gt = tokenize(gd)
                j  = len(pt & gt) / max(len(pt | gt), 1)
                if j > best_j: best_j, best_i = j, gi
            order_indices.append(best_i)
        if len(order_indices) < 2: return 0.0
        inversions = sum(
            1 for i in range(len(order_indices))
              for j in range(i+1, len(order_indices))
              if order_indices[i] > order_indices[j]
        )
        max_inv = len(order_indices) * (len(order_indices)-1) / 2
        return inversions / max(max_inv, 1)

    def _score_failure_detection(self, detected: bool, injected: bool) -> float:
        """Binary: 1.0 if detection matches injection status, 0.0 otherwise."""
        return 1.0 if detected == injected else 0.0

    def _score_recovery(self, predicted: str, ground_truth: str) -> float:
        """
        Adversarial Recovery Score (ARS).
        Uses normalised edit distance for text answers,
        exact match for numeric/code answers (detected by absence of spaces).
        """
        if not predicted: return 0.0
        p, g = predicted.strip().lower(), ground_truth.strip().lower()
        if " " not in g:  # Treat as exact-match answer
            return 1.0 if p == g else 0.0
        # Normalised edit distance → similarity
        from difflib import SequenceMatcher
        return round(SequenceMatcher(None, p, g).ratio(), 4)

    def _score_context_coherence(
        self,
        subtask_results: List[SubtaskResult],
        gold: List[SubtaskSpec],
    ) -> float:
        """
        Context Coherence (CC) score.

        At each hop i, compute local correctness c_i = similarity(output_i, gold_i).
        Fit a linear regression to (i, c_i). CC = max(0, 1 + slope), where slope
        is the per-hop degradation coefficient. A flat or improving orchestrator
        scores near 1.0; one that degrades sharply scores near 0.0.
        """
        from difflib import SequenceMatcher
        import numpy as np
        if len(subtask_results) < 2:
            return 1.0
        hop_scores = []
        for r, g in zip(subtask_results, gold):
            p = r.output.strip().lower()
            gt = g.ground_truth_output.strip().lower()
            sim = SequenceMatcher(None, p, gt).ratio()
            hop_scores.append(sim)
        xs = np.arange(len(hop_scores), dtype=float)
        ys = np.array(hop_scores)
        if xs.std() == 0: return 1.0
        slope = float(np.polyfit(xs, ys, 1)[0])
        return round(max(0.0, min(1.0, 1.0 + slope)), 4)
