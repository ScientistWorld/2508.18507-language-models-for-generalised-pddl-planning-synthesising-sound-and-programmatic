from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1]))

from data.pddl import action_from_signature, apply_action, load_task


EXPERIMENT_PATHS = {
    "ferry_generalized_planning": {
        "domain": Path("data/ferry/domain.pddl"),
        "test_dir": Path("data/ferry/test"),
    },
    "ferry_symbolic_renaming": {
        "domain": Path("data/ferry_symbolic/domain.pddl"),
        "test_dir": Path("data/ferry_symbolic/test"),
    },
    "official_ferry_ipc_subset": {
        "domain": Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry/domain.pddl"),
        "test_dir": Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry/testing"),
    },
}


def validate_result(domain_path: Path, problem_path: Path, result: dict) -> dict:
    task = load_task(domain_path, problem_path)
    state = task.init
    plan = result.get("plan") if isinstance(result, dict) else None
    attempted = isinstance(plan, list) and len(plan) > 0
    executable = attempted
    for signature in plan if isinstance(plan, list) else []:
        try:
            action = action_from_signature(task, signature)
            state = apply_action(action, state)
        except Exception:
            executable = False
            break
    goal = executable and task.is_goal(state)
    solved = bool(executable and goal)
    return {
        "attempted": attempted,
        "executable_plan": executable,
        "goal_reached": goal,
        "solved": solved,
        "plan_length": len(plan) if solved and isinstance(plan, list) else 0,
    }


def evaluate_artifact(path: Path) -> tuple[str, str, dict]:
    artifact = json.loads(path.read_text())
    experiment = artifact.get("experiment", "ferry_generalized_planning")
    if experiment not in EXPERIMENT_PATHS:
        raise ValueError(f"Unknown experiment {experiment!r}; add its fixed benchmark paths to eval/evaluate_plans.py")
    domain = EXPERIMENT_PATHS[experiment]["domain"]
    test_dir = EXPERIMENT_PATHS[experiment]["test_dir"]
    problem_names = sorted(path.stem for path in test_dir.glob("*.pddl"))
    if not problem_names:
        raise ValueError(f"No PDDL problems found in fixed benchmark directory {test_dir}")
    solved = 0
    attempted = 0
    executable = 0
    unsolved = 0
    total_length = 0
    artifact_results = artifact.get("results", {})
    details = {}
    for name in problem_names:
        metrics = validate_result(domain, test_dir / f"{name}.pddl", artifact_results.get(name, {}))
        details[name] = metrics
        solved += int(metrics["solved"])
        attempted += int(metrics["attempted"])
        executable += int(metrics["executable_plan"])
        unsolved += int(not metrics["solved"])
        total_length += metrics["plan_length"]
    n = len(problem_names)
    return experiment, artifact["method"], {
        "coverage": solved,
        "coverage_rate": solved / n if n else 0.0,
        "artifact_completion_rate": attempted / n if n else 0.0,
        "executable_plan_rate": executable / n if n else 0.0,
        "sound_plan_rate": solved / attempted if attempted else 1.0,
        "unsolved_rate": unsolved / n if n else 0.0,
        "mean_plan_length": total_length / solved if solved else 0.0,
        "num_problems": n,
        "details": details,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts", nargs="+", default=["outputs/lmplan_ferry.json", "outputs/random_ferry.json"])
    parser.add_argument("--output", default="scoring/scores.json")
    args = parser.parse_args()

    experiments = {}
    seen: set[tuple[str, str]] = set()
    for artifact_path in args.artifacts:
        path = Path(artifact_path)
        if not path.exists():
            raise FileNotFoundError(f"Missing artifact: {path}")
        experiment, method, metrics = evaluate_artifact(path)
        key = (experiment, method)
        if key in seen:
            raise ValueError(f"Duplicate artifact for experiment={experiment!r}, method={method!r}")
        seen.add(key)
        experiments.setdefault(experiment, {"results": {}})
        experiments[experiment]["results"][method] = {k: v for k, v in metrics.items() if k != "details"}
    reference_path = Path("scoring/reference.json")
    if reference_path.exists():
        reference = json.loads(reference_path.read_text())
        required = set(reference.get("experiments", {}))
        missing = sorted(required - set(experiments))
        if missing:
            raise ValueError(f"Missing required score experiments: {', '.join(missing)}")
    scores = {"experiments": experiments}
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(scores, indent=2))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
