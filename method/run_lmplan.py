"""Run LMPLAN (released LM programs) on a gym experiment.

Writes one artifact ``outputs/<method>__<experiment>.json`` in the gym's output
format: ``{"method", "experiment", "results": {problem: {"plan": [...]}}}``.
Per-problem results are appended to a JSONL cache next to the output so an
interrupted job resumes where it stopped.

    python -m method.run_lmplan --experiment official_rovers_ipc_subset \
        --mode policy_value --method official_pilm_plus_vlm
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from data.pddl import load_task  # noqa: E402
from method.lmplan import solve  # noqa: E402

BENCH = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023")
PROGRAMS = Path("method/official_generated/out/python/lt_ipc_2023")
VALIDATED_CSV = Path("method/lmplan_official/results/validated_llms_lt_ipc_23.csv")

# Experiments scored by the gym: IPC 2023 Learning Track domain and test instances.
EXPERIMENTS = {
    "official_ferry_ipc_subset": ("ferry", [f"{t}_{i:02d}" for t in ("p0", "p1", "p2") for i in range(1, 31)]),
    "official_rovers_ipc_subset": ("rovers", [f"p0_{i:02d}" for i in range(1, 31)] + [f"p1_{i:02d}" for i in range(1, 11)]),
}
# The gym's held-out slice is the even-numbered instance of each tier.
TEST_ONLY = {exp: [n for n in names if int(n.split("_")[1]) % 2 == 0] for exp, (_, names) in EXPERIMENTS.items()}

# Fixed per-problem compute budget: number of state evaluations (policy or value-function calls).
DEFAULT_BUDGET = 10_000


def validated_program(domain: str, kind: str) -> Path:
    """The authors' validation-selected program for a domain (kind: policy|heuristic)."""
    with VALIDATED_CSV.open() as fh:
        for row in csv.DictReader(fh):
            if row["domain"] == domain and row["mode"] == kind:
                return PROGRAMS / domain / kind / f"{row['model']}_seed{row['seed']}.py"
    raise KeyError(f"no validated {kind} for {domain}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment", required=True, choices=sorted(EXPERIMENTS))
    ap.add_argument("--mode", required=True, choices=["policy", "value", "policy_value", "goal_count", "policy_value_lazy"])
    ap.add_argument("--method", required=True, help="method name written into the artifact")
    ap.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--policy", type=Path, default=None, help="override policy program ('none' = random policy)")
    ap.add_argument("--heuristic", type=Path, nargs="+", default=None,
                    help="override value-function program(s); several = one queue each")
    ap.add_argument("--test-only", action="store_true", help="run only the held-out slice problems")
    ap.add_argument("--only", default="", help="comma-separated problem names to run (debugging)")
    ap.add_argument("--output", type=Path, default=None)
    args = ap.parse_args()

    domain, names = EXPERIMENTS[args.experiment]
    if args.test_only:
        names = TEST_ONLY[args.experiment]
    if args.only:
        keep = set(args.only.split(","))
        names = [n for n in names if n in keep]
    policy = args.policy or validated_program(domain, "policy")
    heuristics = args.heuristic or [validated_program(domain, "heuristic")]
    heuristic = heuristics if len(heuristics) > 1 else heuristics[0]
    output = args.output or Path("outputs") / f"{args.method}__{args.experiment}.json"
    cache = output.with_suffix(".cache.jsonl")
    output.parent.mkdir(parents=True, exist_ok=True)

    done: dict[str, dict] = {}
    if cache.exists():
        for line in cache.read_text().splitlines():
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("budget") == args.budget and rec.get("mode") == args.mode:
                done[rec["problem"]] = rec["result"]

    domain_file = BENCH / domain / "domain.pddl"
    with cache.open("a") as fh:
        for name in names:
            if name in done:
                continue
            t0 = time.process_time()
            task = load_task(domain_file, BENCH / domain / "testing" / f"{name}.pddl")
            result = solve(task, args.mode, args.budget, policy, heuristic, args.seed, name)
            result["cpu_sec"] = round(time.process_time() - t0, 2)  # informational only
            done[name] = result
            fh.write(json.dumps({"problem": name, "budget": args.budget, "mode": args.mode, "result": result}) + "\n")
            fh.flush()
            print(f"[{args.method}/{args.experiment}] {name} solved={bool(result['plan'])} "
                  f"len={len(result['plan'])} evals={result['evaluations']} cpu={result['cpu_sec']}", flush=True)

    artifact = {
        "method": args.method,
        "experiment": args.experiment,
        "mode": args.mode,
        "budget_evaluations": args.budget,
        "policy_program": str(policy) if args.mode in {"policy", "policy_value", "policy_value_lazy"} else None,
        "heuristic_programs": [str(h) for h in heuristics] if args.mode in {"value", "policy_value", "policy_value_lazy"} else None,
        "results": {n: done[n] for n in names if n in done},
    }
    output.write_text(json.dumps(artifact))


if __name__ == "__main__":
    main()
