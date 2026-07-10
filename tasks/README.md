# PrincipalBench Task Dataset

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
