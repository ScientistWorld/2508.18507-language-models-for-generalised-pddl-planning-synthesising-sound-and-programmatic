# Evaluation

## Metrics

- **Coverage:** number of test problems solved within the per-problem budget. Higher is better. The paper reports per-domain coverage out of 90 and total coverage out of 900.
- **Soundness:** whether returned plans are valid under the PDDL domain transition model. Higher valid-plan rate is better; invalid returned plans should count against the solver.
- **Completeness status:** whether the evaluated procedure preserves the completeness guarantee claimed for that procedure. This is a constraint metric for search-based settings, not a coverage metric.
- **Symbolic-renaming robustness:** coverage after replacing type, predicate, function, action, and object names with arbitrary symbols. Higher coverage is better; comparison to semantic-name coverage tests sensitivity to natural-language labels.

## Baselines and Targets

The main benchmark uses 10 IPC 2023 Learning Track domains: Blocksworld, Childsnack, Ferry, Floortile, Miconic, Rovers, Satellite, Sokoban, Spanner, and Transport. Each domain has 90 held-out test problems.

Reported total coverage targets from the paper:

- hFF: 430
- CPS25: 373, with unsupported Childsnack and Satellite domains
- WLGOOSE: 502
- LAMA: 557
- Proposed solver variant A: 397
- Proposed solver variant B: 563
- Proposed solver variant C: 424
- Proposed validation-selected variant: 630

Reported symbolic-renaming totals:

- Proposed variant A with semantic names: 397
- Proposed variant A with symbolic names: 406
- Proposed variant B with semantic names: 563
- Proposed variant B with symbolic names: 424

## Evaluation Protocol

Evaluate on the IPC 2023 Learning Track validation/test structure used by the paper. Use only small training/validation problems when selecting or tuning a solver for a domain, then evaluate once on the 90 test problems per domain. Each test problem gets a fixed budget of 1800 seconds and 8 GB memory. Coverage counts only solved problems with valid plans. Evaluation code should be method-agnostic: it should accept plans or solver outputs from any approach and verify them against the PDDL problem rather than importing the reproduced method.
