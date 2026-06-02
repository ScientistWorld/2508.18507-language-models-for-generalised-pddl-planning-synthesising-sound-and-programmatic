# Research Direction

## Research Problem

This benchmark is about generalised planning for PDDL domains: producing reusable solver behavior from small same-domain examples and applying it to larger held-out planning instances. The scientific question is whether programmatic, domain-level solver components can improve planning coverage while preserving formal plan validity.

## Core Contribution

The paper's contribution is the synthesis and use of reusable programs for PDDL planning, especially programs that act as domain-level value functions, policies, or guidance for search. A scientist should improve this class of reusable programmatic planning methods, not replace the task with direct per-instance plan generation or an unrelated planner portfolio tuned on the test set.

## Approach Scope

In-bounds work may change how domain-level programs are generated, selected, represented, validated, or combined with search. It may also improve the planner interface around those programs, the validation score used to choose among candidates, or the way generated guidance is incorporated into sound search. The method must still operate on PDDL domains/problems and produce plans that can be validated by the PDDL transition model.

## Out Of Bounds

- Replacing the research question with direct natural-language plan prompting for each test problem.
- Using a general-purpose planner alone without a reusable learned or synthesized domain-level component.
- Tuning solver choices on the held-out test instances.
- Reporting coverage for plans that are not validated under the PDDL domain.
- Claiming completeness for an incomplete controller, rollout, retry loop, or bounded search.
- Switching to a much stronger model or much larger sampling budget as the main source of improvement.
