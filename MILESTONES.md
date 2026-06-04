# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-06-04 07:11] - core_claim_plus
- Scaled Ferry semantic and symbolic-renaming experiments run end-to-end with independently validated plans.
- Added upstream LMPLAN source, released generated programs, and an official IPC Ferry subset job path for the next container run.

### [2026-06-04 08:00] - none
- Audit found the scaled Ferry results depended on hand-authored domain-specific programs, so they cannot support reproduction milestones.
- Narrowed the scored benchmark to the official released LMPLAN Ferry subset; a container job must run it before claiming `method_runs` or higher.

### [2026-06-04 09:00] - none
- Environment setup could not build the public upstream C++ extension because the released source references missing headers.
- Replaced that dependency with a direct released-program runner over the packaged pure-Python PDDL transition model; one-instance smoke tests pass for policy, value, and policy-plus-value modes.

### [2026-06-04 09:45] - core_claim
- CPU job `f9634acf-8ab` completed successfully in the packaged container.
- Released LMPLAN Ferry programs solved 8/8 official `p0` test instances for policy, value, and policy-plus-value modes with independently validated sound plans.
- Expanded the default official subset target to all 30 `p0` test instances for the next job.

### [2026-06-04 07:47] - core_claim_plus
- CPU job `860cf6ef-ba0` completed successfully in the packaged container.
- Released LMPLAN Ferry programs solved all 30 official `p0` test instances in policy, value, and policy-plus-value modes with independently validated sound plans.
- Added applicability indexes to the shared PDDL loader and expanded the next default target to 60 official `p0` plus `p1` Ferry test instances.

## Stop Justification
- Not stopped. Current submission expands the official Ferry subset from 30 `p0` instances to 60 `p0` plus `p1` instances.
