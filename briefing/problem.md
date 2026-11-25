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
