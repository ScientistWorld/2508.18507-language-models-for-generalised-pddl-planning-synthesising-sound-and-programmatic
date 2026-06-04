from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[2]))

from data.pddl import action_from_signature, apply_action, load_task


SLICE = "test"
EXPERIMENT_PATHS = {
    "official_ferry_ipc_subset": {
        "domain": Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry/domain.pddl"),
        "test_dir": Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry/testing"),
    },
}
PROBLEM_RE = re.compile(r"^p(?P<group>[0-9]+)_(?P<index>[0-9]+)$")


def reference_experiments() -> set[str]:
    path = Path("scoring/reference.json")
    if not path.exists():
        return set(EXPERIMENT_PATHS)
    reference = json.loads(path.read_text())
    return set(reference.get("experiments", {})) & set(EXPERIMENT_PATHS)


def discover_artifacts() -> list[Path]:
    required_experiments = reference_experiments()
    artifacts = []
    for path in sorted(Path("outputs").glob("*.json")):
        try:
            artifact = json.loads(path.read_text())
        except json.JSONDecodeError:
            continue
        if artifact.get("experiment") in required_experiments:
            artifacts.append(path)
    if not artifacts:
        raise FileNotFoundError("No output artifacts found for reference experiments under outputs/*.json")
    return artifacts


def split_problem_names(test_dir: Path) -> list[str]:
    groups: dict[str, list[tuple[int, str]]] = {}
    for path in sorted(test_dir.glob("*.pddl")):
        match = PROBLEM_RE.match(path.stem)
        if not match:
            continue
        groups.setdefault(match.group("group"), []).append((int(match.group("index")), path.stem))
    selected = []
    for group in sorted(groups, key=int):
        ordered = [name for _, name in sorted(groups[group])]
        selected.extend(name for offset, name in enumerate(ordered) if offset % 2 == 1)
    if not selected:
        raise ValueError(f"No split-compatible PDDL problems found in {test_dir}")
    return selected


def validate_result(domain_path: Path, problem_path: Path, result: dict | None) -> dict:
    task = load_task(domain_path, problem_path)
    state = task.init
    plan = result.get("plan") if isinstance(result, dict) else None
    attempted = isinstance(plan, list) and len(plan) > 0
    valid = attempted
    for signature in plan if isinstance(plan, list) else []:
        try:
            action = action_from_signature(task, signature)
            state = apply_action(action, state)
        except Exception:
            valid = False
            break
    goal = valid and task.is_goal(state)
    solved = bool(valid and goal)
    return {
        "attempted": attempted,
        "valid_plan": valid,
        "goal_reached": goal,
        "solved": solved,
        "plan_length": len(plan) if solved and isinstance(plan, list) else 0,
    }


def evaluate_artifact(path: Path) -> tuple[str, str, dict]:
    artifact = json.loads(path.read_text())
    experiment = artifact.get("experiment")
    if experiment not in EXPERIMENT_PATHS:
        raise ValueError(f"Unknown experiment {experiment!r}; this slice scores {sorted(EXPERIMENT_PATHS)}")

    domain = EXPERIMENT_PATHS[experiment]["domain"]
    test_dir = EXPERIMENT_PATHS[experiment]["test_dir"]
    problem_names = split_problem_names(test_dir)

    solved = 0
    attempted = 0
    valid = 0
    failed_attempts = 0
    total_length = 0
    artifact_results = artifact.get("results", {})
    details = {}
    for name in problem_names:
        metrics = validate_result(domain, test_dir / f"{name}.pddl", artifact_results.get(name, {}))
        details[name] = metrics
        solved += int(metrics["solved"])
        attempted += int(metrics["attempted"])
        valid += int(metrics["valid_plan"])
        failed_attempts += int(metrics["attempted"] and not metrics["solved"])
        total_length += metrics["plan_length"]

    n = len(problem_names)
    return experiment, artifact["method"], {
        "coverage": solved,
        "coverage_rate": solved / n if n else 0.0,
        "artifact_completion_rate": attempted / n if n else 0.0,
        "executable_plan_rate": valid / n if n else 0.0,
        "sound_plan_rate": valid / attempted if attempted else 0.0,
        "failed_attempt_rate": failed_attempts / n if n else 0.0,
        "mean_plan_length": total_length / solved if solved else 0.0,
        "num_problems": n,
        "details": details,
    }


def required_methods(path: Path) -> dict[str, set[str]]:
    if not path.exists():
        return {}
    scores = json.loads(path.read_text())
    out = {}
    for experiment, payload in scores.get("experiments", {}).items():
        results = payload.get("results", {}) if isinstance(payload, dict) else {}
        out[experiment] = set(results)
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("artifacts", nargs="*", help="Method output artifacts to score.")
    parser.add_argument("--output", default="scoring/scores_test.json")
    parser.add_argument("--require-methods-from", default="scoring/scores_train.json")
    args = parser.parse_args()

    artifact_paths = [Path(p) for p in args.artifacts] if args.artifacts else discover_artifacts()
    experiments: dict[str, dict] = {}
    seen: set[tuple[str, str]] = set()
    for artifact_path in artifact_paths:
        if not artifact_path.exists():
            raise FileNotFoundError(f"Missing artifact: {artifact_path}")
        experiment, method, metrics = evaluate_artifact(artifact_path)
        key = (experiment, method)
        if key in seen:
            raise ValueError(f"Duplicate artifact for experiment={experiment!r}, method={method!r}")
        seen.add(key)
        experiments.setdefault(experiment, {"_slice": SLICE, "results": {}})
        experiments[experiment]["results"][method] = {k: v for k, v in metrics.items() if k != "details"}

    required = required_methods(Path(args.require_methods_from))
    if required:
        filtered: dict[str, dict] = {}
        missing = []
        for experiment, methods in sorted(required.items()):
            available = experiments.get(experiment, {}).get("results", {})
            absent = sorted(methods - set(available))
            if absent:
                missing.append(f"{experiment}: {', '.join(absent)}")
                continue
            filtered[experiment] = {
                "_slice": SLICE,
                "results": {method: available[method] for method in sorted(methods)},
            }
        if missing:
            raise ValueError(
                "Test slice is missing method entries present in scores_train.json: "
                + "; ".join(missing)
            )
        experiments = filtered

    missing_experiments = sorted(reference_experiments() - set(experiments))
    if missing_experiments:
        raise ValueError(f"Missing required score experiments: {', '.join(missing_experiments)}")

    scores = {"slice": SLICE, "experiments": experiments}
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(scores, indent=2))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
