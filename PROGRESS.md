# Progress

## What Works

The workspace includes the upstream LMPLAN source tree, released generated Ferry solver programs from the paper repository, a runner for a small official IPC 2023 Ferry test subset, and independent PDDL plan validation for emitted artifacts.

The earlier scaled Ferry path remains in the workspace as auxiliary code, but it is no longer advertised or scored because audit found that its generated programs were hand-authored and therefore could not support reproduction milestones.

## Results

Previous CPU jobs validated only the now-deprecated scaled Ferry path. Current `scoring/scores.json` intentionally contains no numeric official-subset results until `scripts/reproduce.sh` runs the official planner stack in the packaged container.

## Remaining

Run the submitted CPU job. If `official_pilm`, `official_vlm`, and `official_pilm_plus_vlm` artifacts are produced and independently validated, the workspace can claim `core_claim` for the official Ferry subset.

## Issues

The paper used paid/API frontier models for synthesis. This workspace packages released generated programs from the authors' repository rather than making new paid API calls.

`README.md` and `manifest.json` are currently bind-mounted to `/dev/null` by the execution environment and cannot be restored from inside the workspace; `git restore` fails with "Device or resource busy".

## Deviations from Paper

- Paper data: IPC 2023 Learning Track problems across 10 domains. Substitute: a small official Ferry subset from the released LMPLAN repository. Reason: validates the actual planner/program path within a tractable CPU job instead of attempting all 900 test cases.
- Paper program synthesis: API calls to DeepSeek-R1 and Gemini variants, 10 candidates per model/domain. Substitute: released generated Ferry programs from the paper repository. Reason: no paid API calls are allowed; using released generated programs preserves the paper's programmatic policy/value computation.
- Paper implementation: Python plus C++/SQLite successor generation. This workspace vendors the upstream LMPLAN Python/C++ implementation for the official subset.
