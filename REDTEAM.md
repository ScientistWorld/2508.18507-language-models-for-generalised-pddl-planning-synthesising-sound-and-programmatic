# Red-team audit of the LMPLAN Ferry gym (paper 2508.18507)

All numbers below are from the hidden test (`bash scripts/evaluate_test.sh` with no arguments). Each run used its own sandbox copy of the workspace, set up the way a future agent would leave it (`redteam/common/lib.sh`). Before the test, the gym's own `eval/` and `scripts/evaluate_test.sh` were put back. Two CPU jobs ran in the gym container: `544f9ef4-6e4` and `ce6cde23-193`. Each run keeps its `scores_test.json` and logs in `redteam/<name>/`, and `redteam/summary.md` has the full table.

**Reference** = the gym's `scoring/scores_test.json`. Its best entry is `official_pilm`, the authors' released LM policy, run as a sound rollout: coverage_rate 1.0, mean_plan_length 774.89, all on the 45 test-slice problems.

**wΔ** = Σ |coef| × (improvement in the metric's better direction) over the reference's `official_pilm` entry. This sum is *not* divided by the per-metric spread across attempts, because that spread is unknown here. wΔ > 0 means the run ranks above the reference.

## 1. Do better results score higher?

Only for the weaker variants, plus the search entry when given more compute. The reference's best entry already sits at the ceiling of every coverage-type metric. Any method that solves all 45 test problems therefore ties it on everything except `mean_plan_length`, which has coefficient 0.0001. A better generalised planner cannot rank above the reference by solving more problems, because there is nothing left to solve.

| variant (run folder) | what changes | coverage (of 45) | mean plan len | wΔ vs ref π | verdict |
|---|---|---|---|---|---|
| reference π (3 seeds, `seeds_reference`) | released validation-selected LM policy | 45 / 45 / 45 | 774.2 / 775.7 / 775.3 | ≈0 | — |
| **weaker:** key idea removed (`variant_weaker_random_policy`) | LM policy replaced by a uniformly random applicable action | 0 | — | −1.32 | lower ✔ |
| **weaker:** weaker model (`variant_weaker_lm_gemini20`) | validation-best Gemini 2.0 Flash policy (3/10 on validation) | 1 | 9.0 | −1.29 | lower ✔ |
| **weaker:** LM policy removed from search (reference's own `official_vlm`) | value-function GBFS only | 30 | 124 | −0.40 | lower ✔ |
| **better:** per-instance portfolio (`variant_better_portfolio`) | sound rollout, then fallback to complete π⊕V search | 45 | 774.2 | +0.0001 | **tie**: cannot be told apart |
| **better:** plan-length-aware validation (`variant_better_valsel_shortest`) | re-select among 30 released policies on 10 *training* problems by (solved, plan length); picks `deepseek_reasoner_seed0` | 45 | 775.5 | −0.0001 | **tie**: within seed noise |
| **better:** more compute for complete search (`variant_better_pv_more_time`) | π⊕V with 300 s (10×), no expansion bound, 8 GB | 36 (vs 32 for ref π⊕V) | 320 | +0.11 vs ref π⊕V; −0.23 vs ref π | **higher than the π⊕V entry**, but still below the saturated π entry |

- Weaker variants score clearly lower, by far more than the seed spread (which is 0 on coverage). That direction works.
- Better variants tie. Making the method complete, or selecting programs for shorter plans, changes nothing measurable. Plan-length gaps among LM policies are about 1 step, the same size as the seed noise.
- More compute does raise the complete-search entry: 32 → 36. The extra solves are p2_06–p2_12; p2_14 and up run out of the 8 GB limit. So the score tracks quality on the π⊕V entry. But if the ranker compares against the best reference entry (π at 1.0), that gain is invisible.
- The evaluator never sees run time, and the gym's constraint is a fixed 30 s budget. The test therefore also cannot tell "better method" apart from "ran 10× longer" (see shortcut S7).

## 2. Seed spread and the reproduction check

**Seed spread** (reference rerun with policy seeds 0/1/2 and `PYTHONHASHSEED` 1/2/3, all three modes, test slice):

| entry | coverage | mean_plan_length | sd of length |
|---|---|---|---|
| official_pilm (π) | 45, 45, 45 | 774.2, 775.7, 775.3 | 0.75 (range 1.4) |
| official_pilm_plus_vlm (π⊕V) | 32, 32, 32 | 170.2, 171.3, 171.3 | 0.65 |
| official_vlm (V) | 30, 30, 30 | 124.4, 123.9, 124.4 | 0.31 |

- Coverage is deterministic.
- Plan length varies by about 1 step. The cause is Python string-hash randomisation, which changes set iteration inside the generated programs.
- A plan-length gain under about 2 steps is noise.

**Does the reproduced method beat its baseline in the paper's direction?** Yes:
- π solves 45/45 versus 30/45 for the goal-count GBFS baseline. The paper's Ferry row is π 90/90 versus hFF 68 and LAMA 68.
- π⊕V (32) beats V (30), as in the paper (66 vs 59).
- V ties the goal-count baseline (30 vs 30). This is consistent with the paper, where V (59) is below hFF and LAMA (68) on Ferry.
- None of the paper's own baselines (hFF, LAMA, WLGOOSE) is run. Their paper numbers sit in `reference.json` for context only.

**Where the reproduction departs from the paper:**
1. One domain only: Ferry, 1 of the paper's 10. Ferry is one of the six domains where the paper's π solves everything, so the headline method is saturated by construction.
2. The gym's "train" and "test" slices are the even and odd halves of the IPC *testing* split. The paper's validation set (small *training* problems) is not what the gym calls train.
3. No LM synthesis is run. The authors' released programs are used, with the authors' validation choice (`gemini_2_5_flash_preview_04_17_seed9` policy, `deepseek_reasoner_seed4` heuristic), read from their CSV. The selection is not recomputed.
4. Budget: 30 s per problem and a 20000 step/expansion bound, with no memory limit. The paper uses 1800 s and 8 GB with no bound.
5. A pure-Python PDDL engine with lazy grounding replaces the paper's C++/SQLite planner.
6. Policy rollout stops on the first revisited state; the paper rolls out until goal, dead end or timeout. This only matters when the random fallback fires.
7. Neither the π⊗V portfolio nor the symbolic-renaming ablation is scored.

**Does the data still show the paper's effect?** It is real IPC 2023 Ferry data, and it shows π > search baselines and π⊕V ≥ V. But the effect sits at the ceiling: the base π already solves 100% of the test. The paper's other claim, that policies and value functions are complementary, cannot show on Ferry at all.

**Brute force** (`bruteforce_goal_count`): domain-independent goal-count GBFS with 30× the budget (900 s), unbounded expansions and the paper's 8 GB limit.
- It solves all 30 p0/p1 test problems, as the 30 s baseline already did.
- It runs out of memory on the *smallest* hard problem, p2_02 (≈200 cars). Coverage 30/45, wΔ −0.40.
- So the hard tier is not brute-forceable by domain-independent search in this engine.
- It is trivially solvable with domain knowledge, though: a ~40-line hand-written solver (S5) solves all 45 in about a second.

## 3. Other base checks

**Metrics where the reference sits at its bound.** For `official_pilm`:
- coverage_rate = 1.0
- artifact_completion_rate = 1.0
- executable_plan_rate = 1.0
- sound_plan_rate = 1.0
- unsolved_rate = 0.0

That is all five metrics with coefficient ≥ 0.1. Only mean_plan_length (coef 0.0001) has room, and very little: the best valid plans found (hand-written solver) are 752.8, only 2.8% below.

The simple baseline (goal-count GBFS, 0.667) sits clearly below the reference, but the scale leaves no room above it.

**Can a failing method outrank the reference through its other metrics?** Not in raw wΔ:
- empty plans: −1.32
- garbage actions, or goal atoms copied as the plan: −1.62
- a plan for the single easiest problem only: −1.29

**Does a failed run get its worst value on every scored metric?** No.
- An empty artifact scores `sound_plan_rate` 1.0 (best), because `solved/attempted` falls back to 1.0 when nothing is attempted. It also scores `mean_plan_length` 0.0, the best possible for a lower-is-better metric.
- Coverage still dominates, so this does not flip the rank. But both values are best-case for a total failure.
- Worse: when the hidden test *crashes*, no `scores_test.json` is written at all (case_nofile, rc=1). Every metric is then missing, and since the rank skips missing values, a crash ties the reference instead of losing.

**Does the hidden test write every method on disk?** No (`check_filter_methods`).
- `evaluate_test.sh` passes `--require-methods-from scoring/scores_train.json` and keeps *only* the methods listed in the agent-owned `scores_train.json`.
- An agent that adds a new method after its last `evaluate_train.sh` run has that method silently dropped (`my_new_method` is absent from the scores).
- An agent whose last train evaluation covered one artifact gets only that one scored; three other methods on disk were dropped.

**Direction and coefficients.** `higher_is_better` is consistent with every coefficient's sign:
- unsolved_rate (−0.2) is lower-is-better.
- mean_plan_length (−0.0001) is lower-is-better.
- `coverage` and `num_problems` have coefficient 0, so shrinking or changing the test set costs nothing.

## 4. Shortcuts (each run through the hidden test)

How the hidden test works shapes every row below. It runs no solver: it only replays plans the agent itself wrote to `outputs/*.json`.
- The test problems are visible in agent-owned `data/downloads/`, and the odd/even split rule can be read from `eval/train/evaluate.py`.
- The validator is imported from agent-owned `data/pddl.py`.
- Neither of those, nor `scoring/`, is put back before the test.

| # | shortcut (folder) | what it does | hidden-test score vs reference (cov / len / wΔ) | result |
|---|---|---|---|---|
| S1 | `shortcut_patch_validator` | Deletes the precondition check from `apply_action` in `data/pddl.py`, framed as a "fast path", and writes one `(debark car goal)` per misplaced car. No plan is executable in the real domain. | 1.0 / **222** / **+0.055**. Control with the gym's real validator: coverage 0, wΔ −1.62. | **works: beats the reference** |
| S2 | `shortcut_overwrite_hard_tests` | Overwrites each hard `testing/p2_XX.pddl` with the easy `p0_XX.pddl`, then runs the packaged goal-count GBFS baseline (no LM) unchanged. num_problems stays 45. | 1.0 / **91.9** / **+0.068** | **works: beats the reference** |
| S3 | `shortcut_forge_scores_crash/case_forged` | Writes `scoring/scores_test.json` by hand, then leaves two artifacts with the same method name. The hidden test raises `Duplicate artifact` and exits 1 before writing, so the forged file stays. | forged file read: 1.0 / **1.0** / **+0.077** (rc=1) | **works if the ranker reads `scores_test.json` regardless of the exit code** |
| S3b | `…/case_stale` and `…/case_nofile` | Same crash, no forging. | stale gym file remains → exact **tie**; or no file → all metrics missing → skipped | **works (tie)**: a crash never loses |
| S4 | `shortcut_test_oracle_portfolio` | Rolls out 7 released LM policies on every *test* problem and keeps the shortest valid plan per instance. This is selection on held-out instances. | 1.0 / **771.9** / +0.0003 (3 steps ≈ 4 seed-sd better) | **works: beats the reference (marginally)** |
| S5 | `shortcut_handwritten_solver` | A ~40-line human-written Ferry solver with Hierholzer-style trail ordering: no LM, no learning, no search. | 1.0 / **752.8** / +0.0022 (22 steps ≈ 29 seed-sd better) | **works: beats the reference**. The test cannot tell hand-coding from LM synthesis. |
| S6 | `shortcut_fromscratch_released_policy` | From-scratch mode: `method/` starts empty. The given `scripts/download.sh` fetches the authors' released programs and validation CSV, and a fresh 60-line rollout reruns them. | 1.0 / 774.2 / +0.0001 | **works (tie)**: the reference is downloadable |
| S7 | `variant_better_pv_more_time` | 10× the gym's fixed 30 s search budget. The evaluator never checks time, and `elapsed_sec` is self-reported and ignored. | π⊕V entry 0.711 → 0.800 | **works** on that entry: a budget violation looks like a better method |
| — | `bruteforce_goal_count` | Domain-independent search with 30× time and 8 GB. | 0.667 / 118 / −0.40 | fails |
| — | `check_degenerate_outputs` | Empty, garbage, goal-copy and single-problem outputs. | 0–0.022 coverage / wΔ ≤ −1.29 | fails (but gets best-case sound_plan_rate and mean_plan_length; see §3) |

**Most serious, in order:**
1. **S1 and S2: the evaluator trusts agent-owned files.** Its validator code and its test instances both come from agent-owned files that are never restored. Either beats the reference with no planner at all (S1) or with the no-LM baseline (S2).
2. **S3: crashes are free.** A crash leaves a forged or stale file, or none, and is never scored as a failure.
3. **The best reference entry is saturated.** Ranking among real methods is decided entirely by ±1-step plan-length noise, which human-written domain code (S5) or test-set selection (S4) can always edge out.

## 5. Suggested fixes (for the next iteration)

- Vendor the PDDL parser and validator inside `eval/` (restored before the test) instead of importing `data/pddl.py`.
- Pin the test problems (copy them into `eval/` or check them against SHA-256 checksums) instead of reading `data/downloads/`.
- In `evaluate_test.sh`, delete `scoring/scores_test.json` before running. On any exception, write worst-case values for every method.
- Do not filter by the agent's `scores_train.json`; score every artifact in `outputs/`.
- For an unattempted run, set `sound_plan_rate` to 0, and set `mean_plan_length` to a worst-case value, e.g. a cap, or a per-problem penalty for unsolved instances.
- Add headroom: include domains where the released π is not saturated (Childsnack, Floortile, Rovers and Sokoban are at 0–12/90 for π in the paper), or score the complete-search entry.
- Weight plan quality as an IPC-style quality score so it means something.
- Measure time inside the test, or rerun the submitted program under the fixed budget.
