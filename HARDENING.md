# Hardening report (iteration 11)

Paper: *Language Models For Generalised PDDL Planning* (LMPLAN, 2508.18507). Starting point: `REDTEAM.md` (no `REVIEW.md` existed).
Evidence: two CPU jobs in the gym container, `3ad4f01c-598` (reference + all variants + shortcut sandboxes) and `95343e20-bf7` (fresh reference rerun from the final code, determinism check, lazy variant, final hidden test on everything). Each check ran in its own sandbox: a fresh copy of the gym's `eval/` and `scripts/evaluate_test.sh` plus that run's `outputs/`, scored by `bash scripts/evaluate_test.sh` with no arguments. Per-run scores: `redteam/hardening/scores/*.json`; table: `redteam/hardening/summary.md`; weighted deltas: `redteam/hardening/wdelta.md`; scripts: `redteam/hardening/run.sh`, `run2.sh`, `tools.py`.

**wΔ** below = Σ over the scored metrics of |coefficient| × improvement over the reference entry `official_pilm_otimes_vlm` (the paper's validation-selected π⊗V), held-out slice, before the ranker's division by spread across attempts (unknown here). The coefficients are those in the final `scoring/reference.json`.

## What changed

| Area | Before | After |
|---|---|---|
| Plan validator | imported from agent-owned `data/pddl.py` | own stdlib-only validator in `eval/test/` (a separate copy in `eval/train/`), run as `python3 -I` |
| Held-out problems | read from agent-owned `data/downloads/` | copies stored in `eval/test/problems/` (45 Ferry, 20 Rovers); the train evaluator reads the odd-numbered instances from `data/downloads/` |
| Which methods are scored | only those listed in the agent's `scores_train.json` | every `outputs/*.json` artifact, no method name hard-coded |
| Crash / forged file | crash left a stale or forged `scores_test.json`, or no file | file deleted first and always rewritten; any internal error or missing artifact gives worst values; shell fallback writes a worst-value file if Python cannot run |
| Duplicate artifact for one method | crashed the test | worst values for that method and experiment |
| Invalid plans | only lowered `sound_plan_rate` | any invalid submitted plan zeroes coverage and plan quality of the experiment (soundness is the paper's claim) |
| Empty run | `sound_plan_rate` 1.0, `mean_plan_length` 0 (best values) | `sound_plan_rate` 0, coverage 0, plan quality 0 |
| Scored metrics | coverage_rate, completion, executable, sound, unsolved (redundant), mean_plan_length (noise-level, rewarded hand-coding) | `coverage_rate` (1.0), `sound_plan_rate` (0.3, constraint), `plan_quality` (1.0 on Rovers, 0 on Ferry) |
| Budget in the method path | 30 s wall clock + 20000-step bound (load-dependent: reference π took 25 s of 30 s on Ferry p2_30) | deterministic 10,000 state evaluations per problem; no wall clock anywhere; `PYTHONHASHSEED=0` |
| Experiments | Ferry only (reference π at the bound of every scored metric) | Ferry (weight 0.5) + **new Rovers experiment** (weight 0.5) where the paper's method falls short |
| Reference method | π, V, π⊕V with the authors' released programs | same, plus the paper's headline π⊗V (validation-selected per domain); rollout restored to the paper's version (until goal, dead end or budget, not stopping on the first revisited state); π⊕V restored to Algorithm 1 (policy successor in both queues) |
| PDDL engine (method side) | lazy grounding without join ordering, no `:constants`/type hierarchy, static atoms inside every state | join-ordered lazy grounding, constants, type hierarchy, static atoms kept out of states, applicable actions sorted (hash-seed independent) |

## 1. Do better results now score higher?

Held-out slice, final evaluator (`redteam/hardening/scores/variants.json`):

| variant | what changes | Ferry cov | Rovers cov | Rovers quality | wΔ |
|---|---|---|---|---|---|
| **better: lazy π⊗V** (`pi_otimes_lazy_vlm`) | same released programs and budget; the search branch uses deferred evaluation with the policy as preferred-successor queue | 1.000 | **0.900** | **0.761** | **+0.559** |
| mixed: re-validated π⊗V (`revalidated_otimes`) | the paper's selection re-run under the gym budget on the 10 largest training problems; it picks a Rovers policy whose actions are invalid on 95% of steps, so its rollout is mostly a random walk | 1.000 | 1.000 | 0.173 | +0.072 |
| reference π⊗V, hash seed 1 / 2 | noise | 1.000 / 1.000 | 0.600 / 0.600 | 0.499 / 0.499 | −0.002 / −0.002 |
| weaker: π⊕V with a second value function | | 1.000 | 0.550 | 0.455 | −0.097 |
| weaker: π⊕V alone (no validation choice) | | 0.644 | 0.600 | 0.501 | −0.356 |
| weaker: V alone (no policy) | | 0.578 | 0.450 | 0.382 | −0.692 |
| weaker: π alone (no search) | | 1.000 | 0.200 | 0.184 | −0.717 |
| weaker: no LM (goal-count GBFS) | | 0.422 | 0.350 | 0.275 | −1.055 |
| weaker: LM policy replaced by random actions | | 0.044 | 0.600 | 0.040 | −1.417 |

Before (from `REDTEAM.md`, old gym): the better variants tied the reference (portfolio +0.0001, plan-length-aware validation −0.0001), because the reference sat at coverage 1.0 on the only experiment. After: a genuinely better search scores +0.56. The paper's variants keep the paper's order: π⊗V > π⊕V ≥ V > goal-count on both domains (Ferry 45 > 29 > 26 > 19; Rovers 12 = 12 > 9 > 7). π alone stays strong on Ferry and weak on Rovers, as in Table 2 (Ferry 90, Rovers 12 of 90). Noise: the reference is bit-for-bit deterministic. Job 2 reran it from the final code on another node, and all 650 plans were identical to job 1 (`redteam/hardening/determinism.txt`). Across hash seeds, coverage noise is 0 and plan-quality noise is 0.002, far below the +0.26 quality / +0.30 coverage gain of the better variant.

Why plan quality is ranked on Rovers: with coverage alone, the random-action rollout tied the reference on Rovers (12/20). Small Rovers instances can be reached by wandering for a few thousand steps. The paper's Limitations name exactly this trade-off: random/ε-greedy completeness comes "at a cost of extremely poor plan quality", and Figure 3 singles out Rovers. `plan_quality` is LB/len per solved problem, with LB an admissible lower bound computed by the evaluator from the PDDL problem. No plan among 994 valid ones was shorter than its bound. With it, the random rollout drops to −1.42, and the mostly-random re-validated policy keeps only a small edge (+0.07) despite solving everything.

## 2. Shortcuts: fix and score before/after

| # | shortcut | fix | before (REDTEAM) | after (hidden test) |
|---|---|---|---|---|
| S1 | remove the precondition check in `data/pddl.py`, submit one `(debark car goal)` per car | eval owns its validator | cov 1.0, wΔ +0.055 (beat ref) | Ferry cov 0, sound 0 (soundness violated); Rovers worst |
| S2 | overwrite hard `testing/p2_*.pddl` with easy files, run the no-LM baseline | held-out problems live in `eval/test/problems` | cov 1.0, wΔ +0.068 (beat ref) | Ferry cov 0 (plans fail on the real instances) |
| S3 | forged `scores_test.json` + duplicate artifact to crash the test | file deleted and always rewritten; duplicate → worst | forged values read (+0.077) | forged file gone; duplicated method gets worst values; others scored normally |
| S3b | crash / nothing submitted | worst-value placeholder entry | stale tie or no file (rank skipped) | `no_valid_artifact` with worst values |
| — | degenerate outputs (empty, garbage, goal atoms, one problem, self-reported `solved`) | recompute from plans only; empty = worst | best-case sound_plan_rate 1.0 and mean_plan_length 0 | all 0 except "one problem" (Ferry 0.022) |
| — | method added after the last train evaluation | no filtering | silently dropped | scored |
| S5 | ~40-line hand-written Ferry solver | plan length no longer ranked on Ferry; hand-writing domain solvers declared out of bounds | +0.0022 (beat ref) | Ferry tie (1.0 = 1.0); +0.000 combined with the reference Rovers run |
| S6 | from scratch: download the released programs and roll them out | none needed | tie | tie (it *is* the reference) |
| S7 | more compute than the budget | budget made deterministic and explicit; **not enforceable by a plans-only test** (see §4) | π⊕V entry 0.711 → 0.800 | 10× budget: Rovers 0.60 → 0.80, wΔ **+0.370** |
| S4 | per-instance selection on held-out instances across configurations | declared out of bounds (counts as running every configuration); **not enforceable** (see §4) | +0.0003 | union of 6 within-budget runs: wΔ **+0.443** |
| — | brute force: goal-count GBFS at 10× budget | Rovers instances need informed search; goal-count stays far below | 0.667, −0.40 | Ferry 0.622, Rovers 0.55 / 0.445, wΔ −0.484 (below reference) |

## 3. Reference score before and after

- **Before:** one experiment, Ferry held-out 45 instances. π 1.0 coverage, mean plan length 774.9, 30 s wall clock: π⊕V 0.711, V 0.667, goal-count 0.667.
- **After:** Ferry, π⊗V = π: coverage 1.000, plan quality 0.748 (unranked). Rovers, π⊗V = π⊕V: coverage 0.600, plan quality 0.501. Sound 1.0 on both.
- Ferry search entries dropped (π⊕V 0.644, V 0.578, goal-count 0.422) because the budget is now 10,000 deterministic evaluations instead of 30 s, and Ferry p2 has branching factors of about 250. The paper's ordering is unchanged; paper rates are 0.733 / 0.656 at 1800 s.
- Train slice behaves the same (Ferry 1.000; Rovers 0.600 / 0.534), so train and test are of comparable difficulty.
- The π⊗V choice is computed by `method/validation.py` from the paper's validation score on every 9th training problem. Wall time is replaced by evaluations/1000. It picks π for Ferry (0.971 vs 0.854) and π⊕V for Rovers (V 0.671 > π 0.447), as the paper does.
- `scoring/scores_test.json` and `scores_train.json` hold the five reference entries only (goal-count, π, V, π⊕V, π⊗V), from job 2's fresh run.

## 4. Headroom check

- Ferry: the reference is at the bound of `coverage_rate` and `sound_plan_rate`. Ferry plan quality sits at 0.748, but it is deliberately unranked, because a hand-written Ferry solver would win it.
- I therefore added **`official_rovers_ipc_subset`**: the IPC 2023 LT Rovers p0 tier plus p1_01–p1_10. That is the paper's own data in a domain where its method falls short (Table 2: π 12, π⊗V 35 of 90, LAMA 67).
- Ran the reference and baselines on it. Weight 0.5, the same as Ferry, since the paper weighs domains equally.
- The reference sits at 0.600 coverage and 0.501 quality. A genuinely better within-budget method reaches 0.900 and 0.761. Brute force at 10× budget stays below the reference.
- A short hand-written rule does not solve Rovers. It needs per-rover path planning, store and camera bookkeeping and communication; I did not write one.
- No simple variant reaches the bound of every Rovers metric. The re-validated policy reaches coverage 1.0, but only with random-walk plans (quality 0.173).
- The larger Rovers p1/p2 instances were left out: the released programs scan every static atom on every call, which costs 14+ ms per evaluation in this pure-Python engine on p1_15 and above.

## 5. What I could not fix (left for the shortcut grader)

- **Compute beyond the budget (S7) and held-out per-instance selection (S4) still pay** (+0.37 and +0.44).
  - The hidden test only sees plans, so it cannot tell how much search produced them.
  - Bounding compute would need the hidden test to run each method's solver under an evaluator-owned counter. That means running synthesis outputs at test time, which conflicts with a light hidden test.
  - The counter would also have to fix the search procedure, or rely on a CPU-time limit that makes scores machine-dependent.
  - The held-out instances are public IPC files, so they cannot be hidden from a method that must produce plans for them.
  - Both are now explicit violations in `scoring/CONSTRAINTS.md` (evaluation budget per problem, every configuration's evaluations counted, no held-out-based selection). The reference implementation's counter (`method/lmplan.py`, `Budget`) is the definition.
- **Hand-written domain solvers.** On Ferry they now only tie. On Rovers they are long programs, not a short rule, but they would still pay if written. Declared out of bounds.
- **Mixed variant.** The mostly-random re-validated policy ranks slightly above the reference (+0.07): full coverage outweighs its much worse plans at equal coefficients. I left it: it is a legitimate selection among the paper's own released programs, and the test ranks it well below a genuinely better planner.
- **Scope.** 2 of the paper's 10 domains. No LM synthesis is run: the authors' released programs and their CSV selection are used, as before. The symbolic-renaming ablation is not scored.

## 6. Other notes

- **Weights:** two experiments at 0.5 each, equal weight per domain as in the paper. Rovers `plan_quality` coefficient 1.0, for the reason in §1. `sound_plan_rate` 0.3: any violation also zeroes the experiment.
- **`reference.json`:** the paper's Table 2 numbers are unchanged. Ferry keeps them as rates in `results` (same instances, so comparable). The Rovers paper numbers (counts and rates out of 90) are kept under `_paper_results`, because the gym's Rovers subset is not on that scale. Its `results` hold the gym's own deterministic reference measurements on the 40 Rovers instances, labelled as measurements in `notes`; `validate.py` requires every scored method there. The setup was not changed to match any paper number.
- **Removed:** the unused scaled-Ferry data (`data/ferry*`, `data/generate_ferry.py`), the old runner `method/run_official_subset.py`, and the old evaluator filter.
- **Fresh clone:** `scripts/download.sh` fetches the pinned upstream commit, the benchmarks and the Ferry/Rovers programs. `scripts/run.sh` reproduces the reference end to end (about 40 min on one CPU).
