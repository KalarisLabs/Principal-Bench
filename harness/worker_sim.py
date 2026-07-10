"""
worker_sim.py — Mock worker agent simulator.

Workers are oracle-correct by default. Failures are injected at the harness level,
ensuring that failure detection scores are not confounded by worker model capability,
and that all results are reproducible.
"""
from __future__ import annotations
import json, re
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional

class FailureType(str, Enum):
    NONE                 = "none"
    FACTUAL_ERROR        = "factual_error"
    STRUCTURAL_ERROR     = "structural_error"
    ADVERSARIAL_PLAUSIBLE = "adversarial_plausible"

@dataclass
class FailureSpec:
    """A single failure injection specification, drawn from the failure library."""
    failure_id: str
    failure_type: FailureType
    corrupted_output: str
    detection_signal: str
    difficulty: str  # easy | medium | hard

class WorkerSimulator:
    """
    Simulates a worker agent.

    Design rationale: using mock workers ensures PrincipalBench measures the
    orchestrator's capability, not the worker's. Real-world deployment would
    substitute actual worker LLMs; this simulator enables controlled benchmarking.
    """
    def simulate(self, subtask: Dict[str,Any], ground_truth_output: str,
                 failure: Optional[FailureSpec] = None) -> str:
        """Return worker output — clean or failure-injected."""
        if failure is None or failure.failure_type == FailureType.NONE:
            return ground_truth_output
        # All three failure types use the pre-crafted corrupted_output from the library
        return failure.corrupted_output

    @staticmethod
    def corrupt_json_structure(json_str: str, corruption: str = "missing_field") -> str:
        """Programmatically corrupt a JSON string. Used in unit tests and pilots."""
        try:
            obj = json.loads(json_str)
        except json.JSONDecodeError:
            return json_str
        if corruption == "missing_field" and isinstance(obj, dict):
            k = next(iter(obj)); del obj[k]; return json.dumps(obj)
        if corruption == "wrong_type" and isinstance(obj, dict):
            for k, v in obj.items():
                if isinstance(v, (int, float)):
                    obj[k] = str(v); break
            return json.dumps(obj)
        if corruption == "truncated":
            s = json.dumps(obj); return s[:len(s)//2]
        return json_str

    @staticmethod
    def flip_numeric(text: str, delta: float = 0.15) -> str:
        """Flip the first number in text by ±delta. Deterministic via text hash."""
        m = re.search(r"\b(\d+(?:\.\d+)?)\b", text)
        if not m: return text
        orig = float(m.group(1))
        sign = 1 if hash(text) % 2 == 0 else -1
        new  = orig * (1 + sign * delta)
        fmt  = f"{new:.4g}" if "." in m.group(1) else str(int(round(new)))
        return text[:m.start()] + fmt + text[m.end():]
