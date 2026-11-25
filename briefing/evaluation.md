# Evaluation

## How To Score

* `bash scripts/evaluate_train.sh` - every artifact in `outputs/*.json` on the train slice -> `scoring/scores_train.json`.
* `bash scripts/evaluate_test.sh` - every artifact on the held-out slice -> `scoring/scores_test.json` (the ranked numbers; the held-out problems are stored in `eval/test/problems/`).
* `bash scripts/evaluate.sh` - both slices together -> `scoring/scores.json`.

All three take no arguments, score every method found, and validate plans with a self-contained PDDL validator in `eval/` (standard library only; nothing from `data/` or `method/` is imported).

## Metrics (per experiment)

| Metric | Direction | Ranked coefficient | Meaning |
|---|---|---|---|
| `coverage_rate` | higher | 1.0 (both experiments) | fraction of held-out problems solved by a valid plan |
| `plan_quality` | higher | 1.0 on Rovers, 0 on Ferry (reported only) | mean over held-out problems of `LB / plan length` for solved problems, 0 for unsolved; `LB` is an admissible plan-length lower bound computed by the evaluator, so only a provably optimal plan reaches 1 |
| `sound_plan_rate` | higher | 0.3 (constraint) | fraction of submitted non-empty plans that are valid solutions; 0 if nothing is submitted |
| `coverage`, `num_problems` | - | 0 | counts, informational |

Experiment weights: 0.5 each.

## Failure Rules

Each of these gives the worst value of every metric for that method and experiment: no artifact; more than one artifact for the same method and experiment; an artifact that is not a JSON object with a `results` mapping; any submitted plan that is not a valid solution (soundness violated). If no usable artifact exists at all, or the evaluator fails, a placeholder entry with worst values is written - the scores file is never missing or stale.

## Context From The Paper

The paper evaluates on all 10 IPC 2023 Learning Track domains (90 test problems each) with 1800 s and 8 GB per problem and reports coverage. Its Ferry and Rovers rows (solved out of 90):

| | hFF | LAMA | WLGOOSE | Variant A | Variant B | Variant C | Validation-selected |
|---|---|---|---|---|---|---|---|
| Ferry | 68 | 68 | 76 | 59 | 90 | 66 | 90 |
| Rovers | 34 | 67 | 37 | 32 | 12 | 35 | 35 |

The gym's Rovers experiment uses a subset of the instances and a deterministic evaluation budget, so its rates are not on the paper's 90-problem denominator. The paper also discusses plan quality as a weakness of some approaches (longer plans than classical planners), which is why plan quality is ranked on Rovers.
