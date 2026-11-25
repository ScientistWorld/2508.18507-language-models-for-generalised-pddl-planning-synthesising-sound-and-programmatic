# Progress

> **Current state (iteration 11, hardening):** see `HARDENING.md`. Two scored experiments (IPC 2023 LT Ferry and Rovers), deterministic 10,000-state-evaluation budget, evaluator-owned validator and held-out problems, plan quality ranked on Rovers. Reproduce with `bash scripts/run.sh`. The sections below describe earlier iterations and are kept for history.


## What Works

The workspace includes the upstream LMPLAN source tree for reference, released generated Ferry policy/value programs from the paper repository, a runner for a small official IPC 2023 Ferry test subset, and independent PDDL plan validation for emitted artifacts. The scored runner dynamically imports the authors' released generated programs and executes LMPLAN's policy rollout, value-guided GBFS, and policy-plus-value preferred search modes over a pure-Python STRIPS transition model.

`scripts/run.sh` now calls the full reproduction path instead of re-evaluating stale outputs. `scripts/reproduce.sh` regenerates a generic goal-count GBFS baseline artifact plus the three released LMPLAN Ferry artifacts before running the shared evaluator.

The earlier scaled Ferry artifacts are no longer advertised or scored because audit found that their generated-style programs were hand-authored and therefore could not support reproduction milestones. The stale hand-authored method files were removed during final verification so the scored workflow points to the official released-program runner only.

## Results

CPU job `60ea6edd-6d0` completed successfully in the packaged container after final verification cleanup and wrote validated Ferry scores on all 90 test instances:

- `goal_count_gbfs`: coverage 60/90, coverage_rate 0.6666666666666666, sound_plan_rate 1.0, mean_plan_length 115.21666666666667

- `official_pilm`: coverage 90/90, coverage_rate 1.0, sound_plan_rate 1.0, mean_plan_length 756.7666666666667
- `official_vlm`: coverage 61/90, coverage_rate 0.6777777777777778, sound_plan_rate 1.0, mean_plan_length 132.55737704918033
- `official_pilm_plus_vlm`: coverage 64/90, coverage_rate 0.7111111111111111, sound_plan_rate 1.0, mean_plan_length 165.25

The paper's reported Ferry row is 90/90 for PILM, 59/90 for VLM, and 66/90 for PILM+VLM, so this reproduction matches the central Ferry policy result exactly and lands within two instances for the value-guided modes.

These results come from dynamically importing the released LMPLAN generated Ferry programs and independently validating the produced PDDL plans.

The standard evaluator now writes the full metric set declared in `scoring/reference.json`: coverage, completion, executable-plan rate, submitted-plan soundness, unsolved rate, mean plan length, and problem count. Missing artifact entries are scored against the fixed benchmark denominator instead of silently shrinking the benchmark.

## Remaining

The current reproduction reaches `secondary_claims` on the full official Ferry split because it validates the paper's policy-only, value-only, and policy-plus-value planning modes. Reaching `majority` would require adding more IPC domains. The packaged released generated programs currently cover Ferry only; extending to the other domains would require either additional released program assets or rerunning the paper's LM synthesis process, which used paid/API models.

Final verification reran `scripts/run.sh`; `scoring/scores.json`, `scoring/scores_train.json`, and `scoring/scores_test.json` are refreshed and pass `python validate.py --compare`.

## Issues

The paper used paid/API frontier models for synthesis. This workspace packages released generated programs from the authors' repository rather than making new paid API calls.

The public LMPLAN Python package currently does not build in this environment because its C++ extension source references missing `include/` headers. The reproduction therefore uses the paper's released generated programs with a local pure-Python PDDL successor generator instead of the upstream C++/SQLite successor implementation.

`README.md` and `manifest.json` are currently bind-mounted to `/dev/null` by the execution environment and cannot be restored from inside the workspace; `git restore` fails with "Device or resource busy".

## Deviations from Paper

- Paper data: IPC 2023 Learning Track problems across 10 domains. Substitute: the full official Ferry split from the released LMPLAN repository, validated on all 90 Ferry test instances. Reason: validates the actual planner/program path within tractable CPU jobs instead of attempting all 900 test cases.
- Paper program synthesis: API calls to DeepSeek-R1 and Gemini variants, 10 candidates per model/domain. Substitute: released generated Ferry programs from the paper repository. Reason: no paid API calls are allowed; using released generated programs preserves the paper's programmatic policy/value computation.
- Paper implementation: Python plus C++/SQLite successor generation. Substitute: pure-Python lazy grounding, successor generation, policy rollout, value-guided GBFS, and preferred policy/value search using the released generated policy/value programs. Reason: the public upstream C++ extension cannot be rebuilt from the released source because required headers are missing, but the reproduced computation still uses the paper's generated program guidance and sound PDDL transitions.
