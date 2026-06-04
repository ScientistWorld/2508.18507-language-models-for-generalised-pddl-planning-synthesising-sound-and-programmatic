# Train/Test Evaluation Design Notes

## Checked

- Read `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` side by side. Train calls `eval.train.evaluate` and writes `scoring/scores_train.json`; test calls `eval.test.evaluate`, writes `scoring/scores_test.json`, and filters to methods present in `scores_train.json` when that file exists.
- Checked `eval/train/` and `eval/test/` for cross-imports. Both slices duplicate their local split logic and only import neutral `data.pddl` utilities.
- Checked for hardcoded method defaults. Both slices discover artifacts from `outputs/*.json` or score explicit artifact paths; they do not pin a specific method name.
- Checked `scoring/reference.json` for paper-agreement metric names or formulas. The metrics score planning success, validity, completion, and plan quality, not closeness to published values.
- Confirmed `scoring/scores_train.json` and `scoring/scores_test.json` do not exist.
- Ran `bash -n` on both train/test shell scripts.

## Changed

- Fixed a shortcut in both evaluators where a missing result was treated as a valid empty plan. Missing or empty plans now count as unattempted, invalid, and unsolved for the slice metrics.
- Added metric-side triangulation to make shortcut behavior visible:
  - `artifact_completion_rate` catches selective omission of hard problems.
  - `executable_plan_rate` catches missing or invalid submitted plans.
  - `sound_plan_rate` now measures executable submitted plans among non-empty submissions instead of rewarding omitted outputs.
  - `failed_attempt_rate` penalizes non-empty submissions that do not reach the goal.
- Added the required `description` fields to every metric in `scoring/reference.json`.

## Runtime Concerns For Runner Iteration

- The train/test split is an even/odd stratification within each official Ferry problem group. This is appropriate for the currently scored single-domain official subset, but it is not an OOD split. If future work adds more LMPlan domains, each domain should get its own train/test slicing rather than pooling all domains into one split.
- The new metrics are emitted by `eval/train/evaluate.py` and `eval/test/evaluate.py`. The legacy unsplit `eval/evaluate_plans.py` was outside this iteration's allowed edit scope and still emits the older metric set, so runtime validation for this design should use `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh`.
- `sound_plan_rate` is now conditioned on non-empty submissions. A method that submits only a few correct plans can still score high on that metric, so it should be interpreted together with `coverage_rate` and `artifact_completion_rate`.
