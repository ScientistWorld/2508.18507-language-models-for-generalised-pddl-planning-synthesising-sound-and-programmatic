# Evaluation Targets

## Primary: official_ferry_ipc_subset
Runs a planning system on the official IPC 2023 Ferry test split, with smaller subsets allowed for intermediate development, using sound PDDL transitions.
- **Metric**: `coverage_rate` (higher is better)
- **Constraint metric**: `sound_plan_rate` (higher is better)
- **Omission metrics**: `artifact_completion_rate` and `unsolved_rate` distinguish genuine failures from selective omission.
- **Executability metric**: `executable_plan_rate` checks that submitted action sequences can be replayed in the PDDL transition model.
- **Baseline**: `goal_count_gbfs` is a runnable domain-independent reference baseline; paper LAMA coverage is retained in `reference.json` for comparison to the reported result.
- **How to run**: `bash scripts/reproduce.sh` or `bash scripts/evaluate.sh <artifact.json>`

## Secondary: official_ferry_ipc_subset
Tracks plan quality among solved official-subset problems.
- **Metric**: `mean_plan_length` (lower is better)
- **How to run**: `bash scripts/evaluate.sh <artifact.json>`
