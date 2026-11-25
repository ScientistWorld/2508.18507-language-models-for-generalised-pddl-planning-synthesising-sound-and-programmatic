# Research Direction

## Research Problem

Generalised planning for PDDL domains: producing reusable solver behaviour from a domain description and small same-domain examples, and applying it to much larger held-out instances. The scientific question is whether automatically produced domain-level knowledge improves coverage and plan quality while every returned plan stays formally valid.

## Where There Is Room

Ferry is close to saturated by the reference; Rovers is not. On Rovers the reference solves 60% of the held-out instances within the budget, and plan quality matters: solvers that only wander into the goal score poorly. Improvements can come from how reusable domain-level behaviour is created, selected, validated or represented, and from how it is combined with sound search under a fixed evaluation budget.

## Out Of Bounds

- Spending more than the per-problem evaluation budget (including by running several configurations per instance and keeping the best).
- Selecting, tuning or debugging on held-out instances.
- Hand-writing domain-specific solvers, policies or heuristics for the benchmark domains.
- Replacing the task with direct per-instance plan generation that bypasses validity, or returning any invalid plan.
- Using a general-purpose planner alone without any reusable domain-level adaptation.
- Switching to a much stronger external model or much larger sampling budget as the main source of improvement.
