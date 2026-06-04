# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

### [2026-06-04 06:59] - core_claim_plus
- Audited the existing Ferry-domain LMPLAN reproduction and confirmed it implements generated policy/value programs, applicability-filtered sound rollout, policy-guided GBFS, and independent artifact validation.
- Restored the prior `core_claim_plus` status after `bash scripts/reproduce.sh` and `python validate.py --compare` passed locally.
- Added a symbol-renamed Ferry ablation locally; submitting a CPU smoke job before claiming `secondary_claims`.

## Stop Justification
- Not stopped. Current packaged milestone is `core_claim_plus`; symbolic-renaming ablation is implemented and awaiting compute-node validation.
