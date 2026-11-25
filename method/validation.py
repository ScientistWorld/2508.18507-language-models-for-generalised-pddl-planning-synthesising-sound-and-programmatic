"""Validation-based program selection (Section 4, "Validation for selecting LM-generated programs").

The paper scores a program on small *training* problems with
``(1 + log(t + 1))^-1`` if it solves a problem in ``t < 60`` seconds and 0
otherwise, and averages over the validation problems. The gym replaces wall
time by its deterministic work measure: ``t = state evaluations / 1000``
(about one second of the released programs' evaluation cost), so selection
never depends on machine load.

* ``select_portfolio`` -- the paper's pi (x) V choice per domain: policy rollout
  if pi alone validates better than V alone, otherwise pi (+) V search.
* ``python -m method.validation --domain rovers`` prints the choice.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from data.pddl import load_task  # noqa: E402
from method.lmplan import solve  # noqa: E402
from method.run_lmplan import BENCH, DEFAULT_BUDGET, validated_program  # noqa: E402

# Appendix D: "every 9th problem in the training split" (p01, p10, ..., p91).
PAPER_VALIDATION = [f"p{i:02d}" for i in range(1, 100, 9)]


def problem_score(solved: bool, evaluations: int) -> float:
    if not solved:
        return 0.0
    t = evaluations / 1000.0
    return 1.0 / (1.0 + math.log(t + 1.0)) if t < 60 else 0.0


def validation_score(domain: str, mode: str, policy: Path | None, heuristic, problems: list[str],
                     budget: int = DEFAULT_BUDGET, cache: dict | None = None) -> float:
    total = 0.0
    for name in problems:
        key = json.dumps([domain, mode, str(policy), str(heuristic), name, budget])
        if cache is not None and key in cache:
            rec = cache[key]
        else:
            task = load_task(BENCH / domain / "domain.pddl", BENCH / domain / "training" / f"{name}.pddl")
            result = solve(task, mode, budget, policy, heuristic, 0, name)
            rec = {"solved": bool(result["plan"]) or task.is_goal(task.init), "evaluations": result["evaluations"]}
            if cache is not None:
                cache[key] = rec
        total += problem_score(rec["solved"], rec["evaluations"])
    return total / len(problems)


def select_portfolio(domain: str, budget: int = DEFAULT_BUDGET) -> dict:
    policy = validated_program(domain, "policy")
    heuristic = validated_program(domain, "heuristic")
    s_pi = validation_score(domain, "policy", policy, heuristic, PAPER_VALIDATION, budget)
    s_v = validation_score(domain, "value", policy, heuristic, PAPER_VALIDATION, budget)
    return {
        "domain": domain,
        "validation_problems": PAPER_VALIDATION,
        "score_policy": s_pi,
        "score_value": s_v,
        "mode": "policy" if s_pi >= s_v else "policy_value",
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", required=True)
    ap.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    ap.add_argument("--output", type=Path, default=None)
    args = ap.parse_args()
    choice = select_portfolio(args.domain, args.budget)
    print(json.dumps(choice, indent=2))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(choice, indent=2))


if __name__ == "__main__":
    main()
