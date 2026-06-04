# Reproduction Milestones

**Current: secondary_claims**

## Progress Log

### [2026-06-04 06:59] - core_claim_plus
- Audited the existing Ferry-domain LMPLAN reproduction and confirmed it implements generated policy/value programs, applicability-filtered sound rollout, policy-guided GBFS, and independent artifact validation.
- Restored the prior `core_claim_plus` status after `bash scripts/reproduce.sh` and `python validate.py --compare` passed locally.
- Added a symbol-renamed Ferry ablation locally; submitting a CPU smoke job before claiming `secondary_claims`.

### [2026-06-04 07:01] - secondary_claims
- CPU test job `d3ece994-e6c` completed with exit code 0 inside the packaged container.
- Verified the main scaled Ferry experiment plus the symbolic-renaming Ferry ablation with independently validated plans.
- Reproduced the paper's secondary symbolic-renaming claim on the scaled Ferry setting: policy rollout and value search remain sound and retain comparable coverage after replacing semantic PDDL names with symbols.

## Stop Justification
- Completed at milestone `secondary_claims`. Higher milestones would require implementing additional IPC domains beyond the packaged Ferry reproduction.
