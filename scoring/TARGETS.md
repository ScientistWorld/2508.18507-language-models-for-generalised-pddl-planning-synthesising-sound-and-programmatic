# Evaluation Targets

Ranked numbers come from `bash scripts/evaluate_test.sh` (held-out slice, `scoring/scores_test.json`); `bash scripts/evaluate_train.sh` gives the same metrics on the train slice.

## official_ferry_ipc_subset (weight 0.5)
- **Benefit**: `coverage_rate` (higher is better, coefficient 1.0) on 45 held-out Ferry instances (tiers p0-p2).
- **Constraint**: `sound_plan_rate` (higher is better, coefficient 0.3); any invalid submitted plan zeroes the experiment.
- **Reported only**: `plan_quality` (coefficient 0), `coverage`, `num_problems`.
- **Reference (gym, held-out)**: validation-selected configuration 1.000 coverage; domain-independent goal-count baseline 0.422.

## official_rovers_ipc_subset (weight 0.5)
- **Benefit**: `coverage_rate` (coefficient 1.0) and `plan_quality` (coefficient 1.0) on 20 held-out Rovers instances (p0 and p1_02-p1_10).
- **Constraint**: `sound_plan_rate` (coefficient 0.3); any invalid submitted plan zeroes the experiment.
- **Reference (gym, held-out)**: validation-selected configuration 0.600 coverage / 0.501 plan quality; goal-count baseline 0.350 / 0.275.

## Paper context
Paper-reported coverage (out of 90, whole domain, 1800 s) is kept in `scoring/reference.json`. Ferry: as rates in `results` and as counts under `_paper_results`. Rovers: only under `_paper_results`, because the gym's Rovers subset is on a different denominator; Rovers `results` hold the gym's own reference measurements.
