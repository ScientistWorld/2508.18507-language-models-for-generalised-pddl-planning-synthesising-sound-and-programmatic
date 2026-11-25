"""Redteam runner for the released LMPlan Ferry programs.

Copied into a sandbox as method/rt_runner.py and run from the sandbox root with
`python -m method.rt_runner ...`. It reuses the reference implementation in
method/run_official_subset.py (rollout, two-queue GBFS, released-program
loading) and only adds: a choice of program files, an explicit policy seed, a
problem slice, a uniformly random policy (the LM policy removed), a per-problem
portfolio, and incremental saving so an interrupted job can resume.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import method.run_official_subset as m  # noqa: E402
from data.pddl import load_task  # noqa: E402

BENCH = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry")
PROGRAMS = Path("method/official_generated/out/python/lt_ipc_2023/ferry")
PROBLEM_RE = re.compile(r"^p(?P<group>[0-9]+)_(?P<index>[0-9]+)$")


def slice_names(test_dir: Path, which: str) -> list[str]:
    """Same grouping rule as eval/train: even offsets are train, odd are test."""
    groups: dict[str, list[tuple[int, str]]] = {}
    for path in sorted(test_dir.glob("*.pddl")):
        match = PROBLEM_RE.match(path.stem)
        if match:
            groups.setdefault(match.group("group"), []).append((int(match.group("index")), path.stem))
    out = []
    for group in sorted(groups, key=int):
        ordered = [name for _, name in sorted(groups[group])]
        for offset, name in enumerate(ordered):
            if which == "all" or (which == "test") == (offset % 2 == 1):
                out.append(name)
    return out


class RandomPolicy:
    """Uniformly random applicable action: the LM policy program removed."""

    def __init__(self, seed: int):
        self.rng = random.Random(seed)

    def __call__(self, state, applicable):
        return self.rng.choice(applicable) if applicable else None


def solve(task, mode, policy_path, heuristic_path, seed, bound, timeout):
    start = time.monotonic()
    deadline = start + timeout
    if mode == "policy":
        return m.policy_rollout(task, m.ReleasedPolicy(task, policy_path, seed), bound, deadline)
    if mode == "random":
        return m.policy_rollout(task, RandomPolicy(seed), bound, deadline)
    if mode == "value":
        return m.gbfs(task, m.ReleasedHeuristic(task, heuristic_path), None, bound, deadline)
    if mode == "policy_value":
        return m.gbfs(task, m.ReleasedHeuristic(task, heuristic_path), m.ReleasedPolicy(task, policy_path, seed), bound, deadline)
    if mode == "portfolio":
        # Per-instance portfolio inside the same per-problem budget: sound policy
        # rollout first, then the sound and complete two-queue search.
        plan = m.policy_rollout(task, m.ReleasedPolicy(task, policy_path, seed), bound, deadline)
        if plan is not None:
            return plan
        return m.gbfs(task, m.ReleasedHeuristic(task, heuristic_path), m.ReleasedPolicy(task, policy_path, seed), bound, deadline)
    raise ValueError(mode)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--mode", required=True, choices=["policy", "random", "value", "policy_value", "portfolio"])
    p.add_argument("--method-name", required=True)
    p.add_argument("--policy", default="gemini_2_5_flash_preview_04_17_seed9")
    p.add_argument("--heuristic", default="deepseek_reasoner_seed4")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--slice", choices=["test", "train", "all"], default="test")
    p.add_argument("--only", nargs="*", default=None, help="restrict to these problem names")
    p.add_argument("--timeout", type=float, default=30.0)
    p.add_argument("--bound", type=int, default=20000)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--mem-gb", type=float, default=0, help="address-space limit (paper: 8 GB)")
    args = p.parse_args()
    if args.mem_gb:
        import resource
        lim = int(args.mem_gb * 1024**3)
        resource.setrlimit(resource.RLIMIT_AS, (lim, lim))

    domain = BENCH / "domain.pddl"
    test_dir = BENCH / "testing"
    names = slice_names(test_dir, args.slice)
    if args.only:
        names = [n for n in names if n in set(args.only)]
    policy_path = PROGRAMS / "policy" / f"{args.policy}.py"
    heuristic_path = PROGRAMS / "heuristic" / f"{args.heuristic}.py"

    payload = {
        "method": args.method_name,
        "experiment": "official_ferry_ipc_subset",
        "mode": args.mode,
        "policy_program": str(policy_path),
        "heuristic_program": str(heuristic_path),
        "seed": args.seed,
        "slice": args.slice,
        "timeout": args.timeout,
        "bound": args.bound,
        "results": {},
    }
    if args.output.exists():  # resume
        old = json.loads(args.output.read_text())
        if {k: old.get(k) for k in ("mode", "policy_program", "seed", "timeout")} == {
            k: payload[k] for k in ("mode", "policy_program", "seed", "timeout")
        }:
            payload["results"] = old.get("results", {})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for name in names:
        if name in payload["results"]:
            continue
        task = load_task(domain, test_dir / f"{name}.pddl")
        start = time.monotonic()
        try:
            plan = solve(task, args.mode, policy_path, heuristic_path, args.seed, args.bound, args.timeout)
            err = ""
        except Exception as exc:  # a crash or MemoryError counts as unsolved
            plan, err = None, repr(exc)[:300]
        elapsed = time.monotonic() - start
        payload["results"][name] = {
            "solved": plan is not None,
            "plan": plan or [],
            "plan_length": len(plan or []),
            "elapsed_sec": elapsed,
            "error": err,
        }
        print(f"{args.method_name} {name} solved={plan is not None} len={len(plan or [])} t={elapsed:.1f}", flush=True)
        args.output.write_text(json.dumps(payload))


if __name__ == "__main__":
    main()
