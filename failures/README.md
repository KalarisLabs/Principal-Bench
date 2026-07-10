# PrincipalBench Failure Injection Library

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
