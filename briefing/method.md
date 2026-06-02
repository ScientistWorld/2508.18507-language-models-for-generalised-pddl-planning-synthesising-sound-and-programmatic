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
