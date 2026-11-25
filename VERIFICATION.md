> Superseded: the gym was redesigned during hardening (iteration 11); see `HARDENING.md`. This report describes the earlier Ferry-only state.

# Verification Report

## Initial Assessment

The workspace entered this verification pass at milestone `secondary_claims`. The claimed result remains justified after the final CPU rerun: the official Ferry row is reproduced at full 90-instance scale, with coverage 90/90, 61/90, and 64/90 for the three reproduced proposed variants versus the paper's 90/90, 59/90, and 66/90. The evaluator reads method output artifacts and independently replays plans through the PDDL transition model.

## Issues Found

- **Minor:** `briefing/problem.md` and `briefing/evaluation.md` used "program" wording in method-agnostic files, which could reveal the paper's solution style to from-scratch agents.
- **Minor:** `eval/train/evaluate.py` and `eval/test/evaluate.py` used the old denominator for `sound_plan_rate`, while the top-level evaluator had already separated submitted-plan soundness from omission penalties.
- **Minor:** `scripts/download.sh` fetched the upstream GitHub repository without pinning a commit, making future fresh-clone downloads vulnerable to upstream drift.
- **Cosmetic:** `scoring/TARGETS.md` did not explicitly list all nonzero omission and executability metrics from `reference.json`.
- **Minor:** A later script update made `scripts/run.sh` regenerate main scores but not train/test scores, which could leave the three score files out of sync after adding new artifacts.
- **Minor:** Method-safe documentation still exposed solution-family terms from the paper in `briefing/evaluation.md`, `scoring/CONSTRAINTS.md`, and `scoring/DIRECTION.md`.
- **Minor:** Stale hand-authored Ferry method files from an earlier rejected path remained tracked even though they were no longer used by the scored workflow.
- **Minor:** The refreshed score files included the runnable local baseline key, but `reference.json` did not yet document that non-paper baseline row, causing validation to reject the score schema.

## Fixes Applied

- Reworded the strict method-agnostic briefing files to describe solver selection and valid plans without revealing the paper's programmatic implementation style.
- Aligned train/test `sound_plan_rate` with the top-level evaluator: it now measures validity among submitted non-empty plans, while `artifact_completion_rate`, `executable_plan_rate`, and `unsolved_rate` separately measure omissions and failures.
- Regenerated `scoring/scores_train.json` and `scoring/scores_test.json` from existing artifacts.
- Pinned `scripts/download.sh` to upstream LMPLAN commit `3e3422ad961fbf35432eaff50d396889bb9c3936`; `curl -I -L --max-time 15 https://github.com/DillonZChen/lmplan.git` resolved successfully to HTTP 200.
- Expanded `scoring/TARGETS.md` to name the completion, executability, soundness, unsolved-rate, and plan-length targets.
- Rewired `scripts/run.sh` to run `scripts/reproduce.sh`, `scripts/evaluate_train.sh`, and `scripts/evaluate_test.sh` in sequence so main/train/test scores refresh together.
- Reworded method-safe documentation to describe the PDDL planning problem, reusable domain-level behavior, and resource constraints without naming the paper's internal solver variants or specific generation models.
- Removed stale tracked files from the rejected hand-authored Ferry path: `method/generated_ferry.py`, `method/lmplan.py`, and `baseline/random_policy.py`.
- Ran CPU job `60ea6edd-6d0` through `scripts/run.sh`; it regenerated the runnable baseline, the three proposed artifacts, and the main/train/test score files.
- Added a documented `goal_count_gbfs` baseline row to `scoring/reference.json` so the local same-evaluator baseline is part of the score schema without implying it is paper-reported.

Validation run:

- `bash -n scripts/download.sh scripts/evaluate.sh scripts/evaluate_train.sh scripts/evaluate_test.sh scripts/reproduce.sh scripts/method.sh scripts/baseline.sh`
- `python -m py_compile eval/evaluate_plans.py eval/train/evaluate.py eval/test/evaluate.py`
- `python validate.py --compare`
- `curl -I -L --max-time 15 https://github.com/DillonZChen/lmplan.git`

All checks passed after the final rerun.

## Final Judgment

The workspace is ready to serve as a research gym. Improve-mode agents can use the packaged reproduction and outputs; from-scratch agents can use the method-agnostic problem definition, data loaders, and evaluator without importing from `method/`. The main limitation is scope: the gym validates the full official Ferry split and three paper-reported variants, not the full 10-domain IPC benchmark.

- Milestone: secondary_claims
- Ready for gym use: yes
- Confidence: high
- Key limitation: covers only the official Ferry domain split rather than all 10 IPC Learning Track domains.
