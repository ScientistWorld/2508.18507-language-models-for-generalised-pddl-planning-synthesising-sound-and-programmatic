# Evaluation Targets

## Primary: ferry_generalized_planning
Tests whether a planner solves held-out Ferry PDDL problems that are larger than the development examples.
- **Metric**: `coverage_rate` (higher is better)
- **How to run**: `bash scripts/reproduce.sh` or `bash scripts/evaluate.sh <artifact.json>`

## Constraint: ferry_generalized_planning
Tests whether returned plans are valid under the PDDL transition model rather than merely plausible action strings.
- **Metric**: `sound_plan_rate` (higher is better)
- **How to run**: `bash scripts/evaluate.sh <artifact.json>`

## Secondary: ferry_generalized_planning
Tracks plan quality among solved problems.
- **Metric**: `mean_plan_length` (lower is better)
- **How to run**: `bash scripts/evaluate.sh <artifact.json>`
