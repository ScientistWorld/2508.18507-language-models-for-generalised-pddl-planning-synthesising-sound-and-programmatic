# Reproduction Milestones

**Current: none**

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

## Stop Justification
- Not stopped. Current submission runs the official LMPLAN subset path in the packaged container.
