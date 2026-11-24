"""Validation-time selection over the 30 released LM policy programs for Ferry.

Paper-style selection on 10 small *training* problems (never the test split):
each released policy is rolled out on training p01, p11, ..., p91. Programs are
ranked by number solved, then by total plan length (shorter first), then by the
paper's speed score sum((1 + log(t + 1))^-1). Writes the ranking as JSON.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import method.run_official_subset as m  # noqa: E402
from data.pddl import load_task  # noqa: E402

BENCH = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry")
PROGRAMS = Path("method/official_generated/out/python/lt_ipc_2023/ferry/policy")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--timeout", type=float, default=10.0)
    args = p.parse_args()
    problems = sorted((BENCH / "training").glob("*.pddl"))[::10][:10]
    rows = []
    for pol in sorted(PROGRAMS.glob("*.py")):
        solved, length, score = 0, 0, 0.0
        for prob in problems:
            task = load_task(BENCH / "domain.pddl", prob)
            t0 = time.monotonic()
            try:
                plan = m.policy_rollout(task, m.ReleasedPolicy(task, pol, 0), 20000, t0 + args.timeout)
            except Exception:
                plan = None
            t = time.monotonic() - t0
            if plan is not None:
                solved += 1
                length += len(plan)
                score += 1.0 / (1.0 + math.log(t + 1.0))
        rows.append({"policy": pol.stem, "solved": solved, "total_plan_length": length, "speed_score": score})
        print(rows[-1], flush=True)
    rows.sort(key=lambda r: (-r["solved"], r["total_plan_length"], -r["speed_score"]))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({"validation_problems": [q.name for q in problems], "ranking": rows}, indent=2))


if __name__ == "__main__":
    main()
