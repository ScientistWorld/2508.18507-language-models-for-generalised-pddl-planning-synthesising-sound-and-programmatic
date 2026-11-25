# Scientist Constraints

## Problem And Data

Generalised PDDL planning: a solver may use the domain file, the 99 small `training/` problems of each domain and the gym's train slice for development, and is evaluated on the larger held-out instances listed in `briefing/problem.md`. Do not add external planning instances of these domains, test-derived examples, or anything derived from the held-out instances.

## Budget (per problem, every method)

At most **10,000 state evaluations** per problem. A state evaluation is one call of any function that scores a state or chooses an action - value function, heuristic, policy, learned model - including calls made inside another such function (e.g. a policy that looks ahead counts every state it scores). A search that expands states without scoring them counts each expanded state. Running several configurations and keeping the best result for an instance counts the evaluations of all of them. The reference implementation counts exactly this (`method/lmplan.py`, class `Budget`); the gym imposes no wall-clock limit. Memory: stay within 8 GB per problem (the paper's limit).

## Selection And Tuning

Program/model/hyper-parameter selection may use training problems and the train slice only. Never run a candidate on held-out instances to decide what to submit, and never select per held-out instance.

## Domain Knowledge

Domain-specific solver behaviour must be produced by an automated procedure from the PDDL domain and training problems (e.g. a learning or synthesis procedure). Hand-writing a domain-specific solver, policy or heuristic for Ferry or Rovers is out of bounds: it measures the author, not the method.

## Soundness

Every returned plan must be valid under the PDDL domain; one invalid plan fails the experiment. Report completeness only for procedures that genuinely preserve it.

## External Resources

Do not make the main source of improvement a much stronger external model, a much larger sampling budget, or paid API calls beyond what the documented pipeline uses. Anything a submitted method needs must be available in the packaged environment or through `scripts/download.sh`.

## Compliance Checklist

- [ ] At most 10,000 state evaluations per problem, counted as defined above.
- [ ] No held-out instance used for selection, tuning, debugging or per-instance choice.
- [ ] No hand-written domain-specific solver, policy or heuristic.
- [ ] Every returned plan is a valid solution.
- [ ] One artifact per method and experiment in `outputs/`.
