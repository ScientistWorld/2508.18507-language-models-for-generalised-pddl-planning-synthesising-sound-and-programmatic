# Evaluation Targets

## Primary: official_ferry_ipc_subset
Runs a planning system on the official IPC 2023 Ferry test split, with smaller subsets allowed for intermediate development, using sound PDDL transitions.
- **Metric**: `coverage_rate` (higher is better)
- **Constraint metric**: `sound_plan_rate` (higher is better)
- **How to run**: `bash scripts/reproduce.sh` or `bash scripts/evaluate.sh <artifact.json>`

## Secondary: official_ferry_ipc_subset
Tracks plan quality among solved official-subset problems.
- **Metric**: `mean_plan_length` (lower is better)
- **How to run**: `bash scripts/evaluate.sh <artifact.json>`
