# Reproduction Milestones

**Current: secondary_claims**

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

### [2026-06-04 07:53] - secondary_claims
- CPU job `6b1bdc9a-fb6` completed successfully in the packaged container.
- Released LMPLAN policy, value, and policy-plus-value modes solved all 60 official `p0` plus `p1` Ferry test instances with independently validated sound plans.
- Added lazy PDDL grounding and real per-problem timeouts so the next job can attempt the full 90-instance Ferry test split, including the much larger `p2` tier.

### [2026-06-04 08:30] - secondary_claims
- CPU job `9ff171db-1ec` completed successfully in the packaged container.
- Reproduced the full official 90-instance Ferry split: policy 90/90, value search 61/90, and policy-plus-value search 65/90, all with independently validated sound plans.
- These Ferry results closely match the paper's reported Ferry row: policy 90/90, value search 59/90, and policy-plus-value search 66/90.

### [2026-06-04 09:05] - secondary_claims
- Tightened the standard evaluator so `scores.json` includes all reference metrics and penalizes missing artifact entries against the fixed 90-instance Ferry split.
- Re-ran `bash scripts/evaluate.sh` and `python validate.py --compare`; all checks passed.

### [2026-06-04 09:10] - secondary_claims
- Final verification found the milestone justified and the workspace ready for gym use.
- Cleaned method-agnostic wording, aligned train/test soundness metrics, pinned the upstream download commit, and wrote `VERIFICATION.md`.

### [2026-06-04 10:07] - secondary_claims
- Final CPU verification job `60ea6edd-6d0` completed successfully through `scripts/run.sh`.
- Refreshed main/train/test scores include the runnable local baseline plus the three reproduced proposed Ferry variants.
- Final validation passes with `python validate.py --compare`; the workspace is ready for gym use at `secondary_claims`.

### [2026-11-25] - secondary_claims
- Hardening (iteration 11): evaluator now owns its validator and held-out problems, scores every artifact, fails closed (crash, duplicate, missing, or any invalid plan = worst values).
- Deterministic 10,000-evaluation budget replaces the load-dependent 30 s wall clock; reference reruns are bit-identical across jobs (650/650 plans).
- Added the Rovers experiment (paper's own data where its method falls short) with an admissible-bound plan-quality metric; reference pi(x)V Ferry 1.000, Rovers 0.600 coverage / 0.501 quality; a better within-budget search reaches 0.900 / 0.761. Details in HARDENING.md.

## Stop Justification
- Completed at milestone `secondary_claims`.
