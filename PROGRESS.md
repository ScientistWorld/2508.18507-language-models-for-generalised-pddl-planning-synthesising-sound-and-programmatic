# Progress

## What Works

The workspace includes the upstream LMPLAN source tree for reference, released generated Ferry policy/value programs from the paper repository, a runner for a small official IPC 2023 Ferry test subset, and independent PDDL plan validation for emitted artifacts. The scored runner dynamically imports the authors' released generated programs and executes LMPLAN's policy rollout, value-guided GBFS, and policy-plus-value preferred search modes over a pure-Python STRIPS transition model.

The earlier scaled Ferry path remains in the workspace as auxiliary code, but it is no longer advertised or scored because audit found that its generated programs were hand-authored and therefore could not support reproduction milestones.

## Results

CPU job `6b1bdc9a-fb6` completed successfully in the packaged container and wrote validated official-subset scores on all 60 official `p0` plus `p1` Ferry test instances:

- `official_pilm`: coverage 60/60, coverage_rate 1.0, sound_plan_rate 1.0, mean_plan_length 113.65
- `official_vlm`: coverage 60/60, coverage_rate 1.0, sound_plan_rate 1.0, mean_plan_length 121.71666666666667
- `official_pilm_plus_vlm`: coverage 60/60, coverage_rate 1.0, sound_plan_rate 1.0, mean_plan_length 117.66666666666667

These results come from dynamically importing the released LMPLAN generated Ferry programs and independently validating the produced PDDL plans.

## Remaining

The current reproduction reaches `secondary_claims` on a 60-instance official Ferry subset because it validates the paper's policy-only, value-only, and policy-plus-value planning modes. The next CPU job expands the default run to all 90 official Ferry test instances. The formerly blocking `p2` tier is now handled with lazy applicable-action grounding instead of materializing every ground action up front.

## Issues

The paper used paid/API frontier models for synthesis. This workspace packages released generated programs from the authors' repository rather than making new paid API calls.

The public LMPLAN Python package currently does not build in this environment because its C++ extension source references missing `include/` headers. The reproduction therefore uses the paper's released generated programs with a local pure-Python PDDL successor generator instead of the upstream C++/SQLite successor implementation.

`README.md` and `manifest.json` are currently bind-mounted to `/dev/null` by the execution environment and cannot be restored from inside the workspace; `git restore` fails with "Device or resource busy".

## Deviations from Paper

- Paper data: IPC 2023 Learning Track problems across 10 domains. Substitute: the official Ferry split from the released LMPLAN repository, currently validated on 60 `p0` plus `p1` test instances and queued for all 90 Ferry instances. Reason: validates the actual planner/program path within tractable CPU jobs instead of attempting all 900 test cases.
- Paper program synthesis: API calls to DeepSeek-R1 and Gemini variants, 10 candidates per model/domain. Substitute: released generated Ferry programs from the paper repository. Reason: no paid API calls are allowed; using released generated programs preserves the paper's programmatic policy/value computation.
- Paper implementation: Python plus C++/SQLite successor generation. Substitute: pure-Python lazy grounding, successor generation, policy rollout, value-guided GBFS, and preferred policy/value search using the released generated policy/value programs. Reason: the public upstream C++ extension cannot be rebuilt from the released source because required headers are missing, but the reproduced computation still uses the paper's generated program guidance and sound PDDL transitions.
