# Overview

- **Paper ID:** 2508.18507
- **Title:** Language Models For Generalised PDDL Planning: Synthesising Sound and Programmatic Policies
- **Domain:** Automated Planning / PDDL / Generalised Planning
- **TL;DR:** LMPLAN prompts language models once per PDDL domain to synthesize reusable Python value functions and policies, then uses those programs inside sound planning procedures that solve more IPC Learning Track test problems than strong planner baselines under fixed time and memory limits.

## Short Summary

The paper studies generalised planning for families of PDDL problems where test instances are larger than the training/validation examples. Its method asks LMs to generate Python programs representing either heuristic value functions or reactive policies, then instantiates those programs on unseen problems from the same domain. The central result is that LM-generated sound policies and a validation-selected policy/search portfolio achieve strong coverage on 10 IPC Learning Track domains. The paper also reports that replacing meaningful PDDL names with arbitrary symbols does not uniformly hurt performance and can improve some value-function results.

## Key Results

- On 900 test problems across 10 domains, the validation-selected LMPLAN portfolio reports 630 solved problems versus 557 for LAMA, 502 for WLGOOSE, and 430 for GBFS with hFF.
- Direct LM-generated policy rollout reports 563 solved problems and solves all 90 instances in 6 domains, but is not complete.
- Adding policy-selected states to value-function search is sound and complete, improving total coverage from 397 to 424 and improving or matching coverage in all 10 domains.
- In the semantic-name ablation, symbolic renaming raises value-function total coverage from 397 to 406, while policy total coverage drops from 563 to 424.

---

# Problem Definition

## Research Question

Can a system solve families of classical planning problems specified in PDDL, where the available examples are small problems from a domain and the evaluation problems are larger, harder instances from that same domain?

The benchmark task is generalised PDDL planning. A solver receives a PDDL domain plus small training problems and must solve unseen, larger test problems from the same domain by returning valid action sequences that reach the goal from the initial state.

## Why It Matters

Many real planning workloads share structure across repeated instances but vary in object count and difficulty. A successful generalised planner exploits that shared structure to solve larger instances reliably, quickly and with short plans.

## The Gym's Instances

Two domains from the IPC 2023 Learning Track (fetched by `scripts/download.sh` into `data/downloads/official_lmplan/benchmarks/lt-ipc-2023/<domain>/`):

| Experiment | Domain | Instances used | Train slice | Held-out slice |
|---|---|---|---|---|
| `official_ferry_ipc_subset` | Ferry | all 90 test instances, tiers p0, p1, p2 | 45 odd-numbered (`p0_01`, `p0_03`, ...) | 45 even-numbered |
| `official_rovers_ipc_subset` | Rovers | tier p0 (30) + `p1_01`-`p1_10` | 20 odd-numbered | 20 even-numbered |

Each domain also has 99 small `training/` problems for development and selection. Test instances are up to two orders of magnitude larger than training problems.

## Rules

* **Budget.** At most 10,000 *state evaluations* per problem, where a state evaluation is one call of any function that scores a state or chooses an action (value function, heuristic, policy, learned model), and a search that expands states without scoring them counts each expanded state. No wall-clock limit is imposed by the gym. The same budget applies to every method, including baselines.
* **Soundness.** Every returned plan must be a valid solution: each action applicable in turn and the goal true at the end. A run that returns even one invalid plan counts as failed for that experiment.
* **No use of held-out instances for decisions.** Selection, tuning and debugging may use the training problems and the train slice only.

## Output Format

One JSON file per method and experiment in `outputs/` (any file name ending in `.json`):

```json
{"method": "my_method", "experiment": "official_rovers_ipc_subset",
 "results": {"p0_02": {"plan": ["(navigate rover0 waypoint1 waypoint2)", "..."]}, "p0_04": {"plan": []}}}
```

An empty or missing plan means "no plan". Any other fields are ignored: the evaluators recompute everything from the plans.

## Success Criteria

Solve as many held-out problems as possible, with valid plans, within the budget, and with short plans where plan quality is ranked.

---

# Paper's Method

## Key Contribution

The paper introduces LMPLAN, a planner that uses language models to synthesize reusable Python programs for PDDL domains. It studies both LM-generated value functions for heuristic search and LM-generated policies for action selection, with soundness enforced by only executing actions that are applicable in the current PDDL state.

## Approach

For each benchmark domain, the synthesis stage prompts an LM with the PDDL domain, two small example problems from that domain, a Gripper PDDL example, and a Python class example. The LM is sampled multiple times to generate candidate value-function classes and policy classes. Candidate programs are selected on small validation problems using a score that rewards solving quickly within 60 seconds.

At test time, LMPLAN instantiates the selected program on each PDDL problem. The value-function variant uses greedy best-first search guided by the generated heuristic. The policy variant repeatedly chooses among currently applicable actions, which makes any returned plan sound even though rollout can fail to terminate or reach the goal. The combined search variant keeps value-function search complete while adding policy-guided states as preferred search candidates. The portfolio variant chooses policy rollout or combined search per domain using validation performance.

The implementation described in the paper combines Python for generated heuristic/policy evaluation with C++ planning data structures and SQLite-style applicable-action generation.

## Main Claims

- **Primary:** LM-generated sound policies and a validation-selected LMPLAN portfolio solve more IPC Learning Track test problems than strong PDDL planning baselines within the same time and memory budget.
- **Primary constraint:** Returned plans remain sound relative to the PDDL domain because generated policies are restricted to applicable actions and generated value functions are used inside sound search.
- **Secondary:** Policy programs often outperform value-function search on easier domains, while value functions and policies are complementary.
- **Secondary:** Adding policy guidance to value-function search preserves soundness and completeness and improves coverage over value-function search alone.
- **Ablation:** Replacing semantic PDDL names with arbitrary symbols does not uniformly degrade LM-generated planning performance and improves value-function coverage in aggregate.

---

# Evaluation

## How To Score

* `bash scripts/evaluate_train.sh` - every artifact in `outputs/*.json` on the train slice -> `scoring/scores_train.json`.
* `bash scripts/evaluate_test.sh` - every artifact on the held-out slice -> `scoring/scores_test.json` (the ranked numbers; the held-out problems are stored in `eval/test/problems/`).
* `bash scripts/evaluate.sh` - both slices together -> `scoring/scores.json`.

All three take no arguments, score every method found, and validate plans with a self-contained PDDL validator in `eval/` (standard library only; nothing from `data/` or `method/` is imported).

## Metrics (per experiment)

| Metric | Direction | Ranked coefficient | Meaning |
|---|---|---|---|
| `coverage_rate` | higher | 1.0 (both experiments) | fraction of held-out problems solved by a valid plan |
| `plan_quality` | higher | 1.0 on Rovers, 0 on Ferry (reported only) | mean over held-out problems of `LB / plan length` for solved problems, 0 for unsolved; `LB` is an admissible plan-length lower bound computed by the evaluator, so only a provably optimal plan reaches 1 |
| `sound_plan_rate` | higher | 0.3 (constraint) | fraction of submitted non-empty plans that are valid solutions; 0 if nothing is submitted |
| `coverage`, `num_problems` | - | 0 | counts, informational |

Experiment weights: 0.5 each.

## Failure Rules

Each of these gives the worst value of every metric for that method and experiment: no artifact; more than one artifact for the same method and experiment; an artifact that is not a JSON object with a `results` mapping; any submitted plan that is not a valid solution (soundness violated). If no usable artifact exists at all, or the evaluator fails, a placeholder entry with worst values is written - the scores file is never missing or stale.

## Context From The Paper

The paper evaluates on all 10 IPC 2023 Learning Track domains (90 test problems each) with 1800 s and 8 GB per problem and reports coverage. Its Ferry and Rovers rows (solved out of 90):

| | hFF | LAMA | WLGOOSE | Variant A | Variant B | Variant C | Validation-selected |
|---|---|---|---|---|---|---|---|
| Ferry | 68 | 68 | 76 | 59 | 90 | 66 | 90 |
| Rovers | 34 | 67 | 37 | 32 | 12 | 35 | 35 |

The gym's Rovers experiment uses a subset of the instances and a deterministic evaluation budget, so its rates are not on the paper's 90-problem denominator. The paper also discusses plan quality as a weakness of some approaches (longer plans than classical planners), which is why plan quality is ranked on Rovers.

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim_plus` | **Status**: done
- **Working time**: 11m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `core_claim` | **Status**: error
- **Working time**: 30m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

### Iteration 2: gpt-5.5
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 27m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-06-04 06:59] - core_claim_plus
- Audited the existing Ferry-domain LMPLAN reproduction and confirmed it implements generated policy/value programs, applicability-filtered sound rollout, policy-guided GBFS, and independent artifact validation.
- Restored the prior `core_claim_plus` status after `bash scripts/reproduce.sh` and `python validate.py --compare` passed locally.
- Added a symbol-renamed Ferry ablation locally; submitting a CPU smoke job before claiming `secondary_claims`.

### [2026-06-04 07:01] - secondary_claims
- CPU test job `d3ece994-e6c` completed with exit code 0 inside the packaged container.
- Verified the main scaled Ferry experiment plus the symbolic-renaming Ferry ablation with independently validated plans.
- Reproduced the paper's secondary symbolic-renaming claim on the scaled Ferry setting: policy rollout and value search remain sound and retain comparable coverage after replacing semantic PDDL names with symbols.

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 51m | **GPU**: 0.0h
- **Jobs**: 7 total (7 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 7 total (7 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 7 total (7 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 9 total (9 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 3m | **GPU**: 0.0h
- **Jobs**: 9 total (9 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 10m | **GPU**: 0.0h
- **Jobs**: 9 total (9 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 12m | **GPU**: 0.0h
- **Jobs**: 10 total (10 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 17m | **GPU**: 0.0h
- **Jobs**: 12 total (12 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `secondary_claims` | **Status**: done
- **Working time**: 52m | **GPU**: 0.0h
- **Jobs**: 14 total (14 completed, 0 failed)

<details>
<summary>Progress Log</summary>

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

</details>


---

# Reproduction Milestones

**Current: secondary_claims**

## Stop Justification
- Completed at milestone `secondary_claims`.
