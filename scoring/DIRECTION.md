# Research Direction

## Research Problem

This benchmark is about generalised planning for PDDL domains: producing reusable solver behavior from small same-domain examples and applying it to larger held-out planning instances. The scientific question is whether domain-level reuse can improve planning coverage while preserving formal plan validity.

## Core Contribution

A scientist should improve reusable, domain-level approaches to PDDL planning rather than replacing the task with direct per-instance plan generation or an unrelated planner portfolio tuned on the test set.

## Approach Scope

In-bounds work may change how reusable domain-level solver behavior is created, selected, represented, validated, or combined with planning. It may also improve the planner interface, validation criteria, or integration of reusable domain knowledge with sound PDDL transitions. The method must still operate on PDDL domains/problems and produce plans that can be validated by the PDDL transition model.

## Out Of Bounds

- Replacing the research question with direct per-instance plan generation.
- Using a general-purpose planner alone without any reusable domain-level adaptation or learned/synthesized component.
- Tuning solver choices on the held-out test instances.
- Reporting coverage for plans that are not validated under the PDDL domain.
- Claiming completeness for an incomplete controller, rollout, retry loop, or bounded search.
- Switching to a much stronger model or much larger sampling budget as the main source of improvement.
