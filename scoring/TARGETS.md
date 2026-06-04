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

## Secondary: ferry_symbolic_renaming
Tests whether the same held-out Ferry problems remain solvable when PDDL names are replaced by arbitrary symbols.
- **Metric**: `coverage_rate` (higher is better)
- **Constraint metric**: `sound_plan_rate` (higher is better)
- **How to run**: `bash scripts/reproduce.sh` or `bash scripts/evaluate.sh <artifact.json>`

## Official Subset: official_ferry_ipc_subset
Runs the released LMPLAN generated programs on a small IPC 2023 Ferry test subset using the upstream planner.
- **Metric**: `coverage_rate` (higher is better)
- **Constraint metric**: `sound_plan_rate` (higher is better)
- **How to run**: `bash scripts/reproduce.sh` or `bash scripts/evaluate.sh <artifact.json>`
