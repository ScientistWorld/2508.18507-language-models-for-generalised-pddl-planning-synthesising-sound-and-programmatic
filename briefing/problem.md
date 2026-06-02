# Problem Definition

## Research Question

Can a system produce reusable programs that solve families of classical planning problems specified in PDDL, where the available examples are small problems from a domain and the evaluation problems are larger, harder instances from that same domain?

The benchmark task is generalised PDDL planning. A solver receives a PDDL domain plus small training/validation problems and must solve unseen test problems from the same domain by returning valid action sequences that reach the goal from the initial state.

## Why It Matters

Many real planning workloads share structure across repeated instances but vary in object count and difficulty. A successful generalised planner can reuse that structure to solve larger instances faster than solving every problem from scratch.

## Success Criteria

A successful system solves many held-out PDDL test problems within a fixed per-problem time and memory budget. Returned plans must be sound: every action must be applicable in sequence under the PDDL transition model and the final state must satisfy the goal. Stronger systems should also preserve completeness when claiming search completeness, generalize from small validation instances to larger test instances, and remain robust when PDDL names are replaced by non-semantic symbols.
