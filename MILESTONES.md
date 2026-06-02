# Reproduction Milestones

**Current: core_claim_plus**

<!-- Milestone levels (update "Current" above as you progress):
  none             — just started, no meaningful progress yet
  method_runs      — the paper's method executes end-to-end without errors
  core_claim       — minimum experiment supports the paper's central claim
  core_claim_plus  — core claim reproduced on additional settings
  secondary_claims — secondary results or contributions reproduced
  majority         — more than half of reported results reproduced
  near_complete    — most results reproduced, only minor gaps remain
  full             — all reported results reproduced
-->

## Progress Log

### [2026-06-02 14:20] - method_runs
- Implemented the LMPLAN-style generated policy/value program instantiation loop for a scaled Ferry PDDL benchmark.
- Implemented independent plan validation and scoring.
- Local smoke test ran end to end with valid plans.

### [2026-06-02 14:58] - core_claim
- CPU test job 81770de1-d9e reran the reproduction in the packaged environment with exit code 0.
- The reproduced LMPLAN-style method solved all 8 scaled Ferry test problems with valid plans, while the random applicable-action baseline solved 0.
- This supports the paper's central sound generalized-planning claim on the scaled Ferry setting.

### [2026-06-02 15:00] - core_claim_plus
- CPU test job 60c0972b-888 reran the expanded reproduction in the packaged environment with exit code 0.
- The reproduced policy-only, value-only, and policy-guided value-search settings all solved 8/8 scaled Ferry test problems with valid plans.
- The random applicable-action baseline remained at 0/8 coverage, so the expanded results preserve a non-trivial method/baseline gap.

## Stop Justification
- Stopped at core_claim_plus. The reusable environment is packaged, validated in the compute container, and records benefit and constraint metrics for the scaled Ferry generalized-planning benchmark. Higher milestones would require adding substantially more IPC-style domains or local model-based program synthesis, which is beyond the current lightweight reproduction scope.
