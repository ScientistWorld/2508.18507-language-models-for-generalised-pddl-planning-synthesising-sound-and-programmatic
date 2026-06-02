# Scientist Constraints

## Problem And Data

Use the same generalised PDDL planning formulation: a solver is selected or synthesized from small problems in a PDDL domain and evaluated on larger held-out problems from that same domain. The benchmark domains are Blocksworld, Childsnack, Ferry, Floortile, Miconic, Rovers, Satellite, Sokoban, Spanner, and Transport from the IPC 2023 Learning Track setup used by the paper.

Do not add external planning instances, domain-specific handcrafted training data, or test-derived examples. The test split must not be used for program selection, prompt tuning, hyperparameter selection, or debugging decisions that are specific to individual test instances.

## Resource Budget

Each test problem must use the same budget as the paper: 1800 seconds and 8 GB memory. Improvements should come from better generalised planning methodology, not from giving a solver more search time, more memory, or more attempts per test problem.

## Model And Program Generation

If using language models for generation, keep the paper's model family budget comparable: DeepSeek-R1, Gemini 2.0 Flash, Gemini 2.5 Flash Preview 04-17, or models with no larger effective capability/cost class unless the benchmark is explicitly updated. Do not improve results by switching to substantially stronger proprietary models, calling many more samples per domain, or manually editing generated programs with test-set knowledge.

## Evaluation

Coverage counts only plans that validate against the PDDL domain and problem. Any approach claiming soundness must return no invalid plans. Any approach claiming completeness must preserve the relevant complete-search procedure under the same finite-state assumptions; a pure rollout or bounded retry loop cannot be reported as complete.

The semantic-renaming ablation must use matched PDDL instances where type, predicate, function, action, and object names are replaced consistently by non-descriptive symbols. No natural-language hints may be added to compensate for removed names.

## Compliance Checklist

- [ ] Uses the 10 IPC 2023 Learning Track domains listed above.
- [ ] Uses the held-out test problems only for final evaluation.
- [ ] Enforces 1800 seconds and 8 GB memory per test problem.
- [ ] Counts coverage only for validated PDDL plans.
- [ ] Reports soundness for every solver result.
- [ ] Reports completeness only for procedures that genuinely preserve it.
- [ ] Does not use extra domain-specific training instances or test-derived examples.
- [ ] Does not use a substantially stronger or more heavily sampled LM generation budget than the paper.
- [ ] Runs symbolic-renaming tests without adding semantic hints.
