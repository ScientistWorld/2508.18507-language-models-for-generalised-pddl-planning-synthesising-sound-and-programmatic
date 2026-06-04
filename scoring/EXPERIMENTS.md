# Experiment Overview

## ferry_generalized_planning
Tests whether a planning system can solve a held-out family of Ferry PDDL problems that are larger than the development examples. The experiment measures both task success and whether the produced plans are actually valid under the domain model, so improvements cannot come from emitting invalid or unverifiable action sequences.

## ferry_symbolic_renaming
Tests whether the held-out Ferry family remains solvable after all meaningful PDDL identifiers are consistently replaced with arbitrary symbols. The experiment measures robustness to losing natural-language naming while still requiring independently validated plans.

## official_ferry_ipc_subset
Tests the same success and validity criteria on released IPC 2023 Ferry benchmark files using released generated solver programs from the paper's upstream repository. This checks that the packaged gym is not only a synthetic Ferry approximation and can execute the original LMPLAN planner stack on a tractable subset.
