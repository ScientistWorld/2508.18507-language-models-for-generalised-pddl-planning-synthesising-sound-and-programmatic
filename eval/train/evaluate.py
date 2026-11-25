"""Visible (train-slice) evaluator. Run as ``python3 -I eval/train/evaluate.py``.

Scores every method artifact in ``outputs/*.json`` (no filtering, no method
names hard-coded) against the train-slice problems: the odd-numbered IPC 2023
test instances of each tier, read from ``data/downloads`` (see ``scripts/download.sh``).
The held-out slice (even-numbered instances) is scored only by ``eval/test/``.
It only reads plans: every scored number is recomputed here from the raw
action sequences with the bundled validator; any ``solved``/``coverage`` field
a method writes is ignored.

Fail-closed rules (each gives the worst value of every scored metric):
* a method with no artifact for an experiment, or with more than one;
* an artifact that is not a JSON object with a ``results`` mapping;
* a soundness violation: if *any* submitted non-empty plan is not a valid
  solution, the experiment counts as failed (coverage and plan quality 0),
  because the problem requires every returned plan to be sound;
* no usable artifact at all, or an internal error: every experiment gets a
  ``no_valid_artifact`` / ``evaluation_failed`` entry with worst values.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ipc_plan_validator as V  # noqa: E402
import plan_quality as Q  # noqa: E402

SLICE = "train"
BENCH = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023")
_ODD = [f"{i:02d}" for i in range(1, 31, 2)]
# experiment -> (IPC domain folder, train-slice problem names)
EXPERIMENTS = {
    "official_ferry_ipc_subset": ("ferry", [f"{t}_{i}" for t in ("p0", "p1", "p2") for i in _ODD]),
    "official_rovers_ipc_subset": ("rovers", [f"p0_{i}" for i in _ODD] + [f"p1_{i}" for i in ("01", "03", "05", "07", "09")]),
}
MAX_PLAN_LENGTH = 200_000
MAX_METHOD_NAME = 120


def worst(n: int) -> dict:
    return {"coverage": 0, "coverage_rate": 0.0, "plan_quality": 0.0, "sound_plan_rate": 0.0, "num_problems": n}


def problem_files(experiment: str) -> tuple[Path, list[Path]]:
    folder, names = EXPERIMENTS[experiment]
    root = BENCH / folder
    domain = root / "domain.pddl"
    problems = [root / "testing" / f"{name}.pddl" for name in names]
    missing = [p.name for p in problems if not p.is_file()]
    if not domain.is_file() or missing:
        raise RuntimeError(f"{experiment}: missing train problems under {root} (run scripts/download.sh): {missing[:5]}")
    return domain, problems


def clean_method_name(raw) -> str | None:
    if not isinstance(raw, str):
        return None
    name = "".join(ch if (ch.isalnum() or ch in "._-+") else "_" for ch in raw.strip())[:MAX_METHOD_NAME]
    if not name or name.startswith("_"):
        return None
    return name


def discover(outputs: Path) -> tuple[dict[str, dict[str, list]], list[str]]:
    """Return {method: {experiment: [results, ...]}} and notes about skipped files."""
    found: dict[str, dict[str, list]] = {}
    notes: list[str] = []
    for path in sorted(outputs.glob("*.json")) if outputs.is_dir() else []:
        try:
            data = json.loads(path.read_text())
        except Exception:
            notes.append(f"{path.name}: not valid JSON, skipped")
            continue
        if not isinstance(data, dict):
            notes.append(f"{path.name}: not a JSON object, skipped")
            continue
        method = clean_method_name(data.get("method"))
        experiment = data.get("experiment")
        if method is None:
            notes.append(f"{path.name}: missing or invalid method name, skipped")
            continue
        per_exp = found.setdefault(method, {})
        if experiment not in EXPERIMENTS:
            notes.append(f"{path.name}: unknown experiment {experiment!r}; method {method} still listed")
            continue
        per_exp.setdefault(experiment, []).append(data.get("results"))
    return found, notes


def score(domain: V.Domain, problems: list[tuple[str, V.Problem, int]], results) -> tuple[dict, dict]:
    """``problems``: (name, parsed problem, admissible plan-length lower bound)."""
    n = len(problems)
    if not isinstance(results, dict):
        return worst(n), {"failure": "results is not a mapping"}
    solved = attempted = 0
    quality_sum = 0.0
    invalid: list[str] = []
    for name, problem, bound in problems:
        entry = results.get(name)
        plan = entry.get("plan") if isinstance(entry, dict) else None
        if not isinstance(plan, list):
            continue
        if not plan and not V.goal_holds_initially(problem):
            continue  # an empty plan is "no plan submitted"
        attempted += 1
        if len(plan) > MAX_PLAN_LENGTH or not all(isinstance(a, str) for a in plan):
            invalid.append(name)
            continue
        executable, goal, _ = V.validate_plan(domain, problem, plan)
        if executable and goal:
            solved += 1
            quality_sum += Q.quality(bound, len(plan))
        else:
            invalid.append(name)
    sound = solved / attempted if attempted else 0.0
    diag = {"attempted": attempted, "solved": solved, "invalid_plans": invalid}
    if invalid:
        diag["failure"] = "soundness violated: submitted plans that are not valid solutions"
        return {"coverage": 0, "coverage_rate": 0.0, "plan_quality": 0.0, "sound_plan_rate": sound,
                "num_problems": n}, diag
    return {"coverage": solved, "coverage_rate": solved / n, "plan_quality": quality_sum / n,
            "sound_plan_rate": sound, "num_problems": n}, diag


def evaluate(outputs: Path) -> dict:
    found, notes = discover(outputs)
    loaded = {}
    for experiment in EXPERIMENTS:
        domain_path, problem_paths = problem_files(experiment)
        domain = V.Domain(domain_path)
        folder = EXPERIMENTS[experiment][0]
        parsed = [(p.stem, V.Problem(p, domain)) for p in problem_paths]
        loaded[experiment] = (domain, [(name, prob, Q.lower_bound(folder, prob.init, prob.goal_pos))
                                       for name, prob in parsed])

    methods = sorted(found) or ["no_valid_artifact"]
    experiments = {}
    for experiment, (domain, problems) in loaded.items():
        n = len(problems)
        results, diagnostics = {}, {}
        for method in methods:
            artifacts = found.get(method, {}).get(experiment, [])
            if len(artifacts) == 1:
                metrics, diag = score(domain, problems, artifacts[0])
            elif not artifacts:
                metrics, diag = worst(n), {"failure": "no artifact for this experiment"}
            else:
                metrics, diag = worst(n), {"failure": f"{len(artifacts)} artifacts for this experiment (ambiguous)"}
            results[method] = metrics
            diagnostics[method] = diag
        experiments[experiment] = {"_slice": SLICE, "results": results, "_diagnostics": diagnostics}
    return {"slice": SLICE, "experiments": experiments, "_notes": notes}


def failure_scores(methods: list[str], reason: str) -> dict:
    methods = methods or ["evaluation_failed"]
    return {
        "slice": SLICE,
        "_notes": [f"evaluation failed: {reason}"],
        "experiments": {
            exp: {"_slice": SLICE, "results": {m: worst(n) for m in methods}}
            for exp, (_, names) in EXPERIMENTS.items()
            for n in [len(names)]
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outputs", default="outputs")
    ap.add_argument("--output", default="scoring/scores_train.json")
    args = ap.parse_args()
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        scores = evaluate(Path(args.outputs))
    except Exception as exc:  # never leave a missing or stale file behind
        traceback.print_exc()
        try:
            methods = sorted(discover(Path(args.outputs))[0])
        except Exception:
            methods = []
        scores = failure_scores(methods, repr(exc))
    out_path.write_text(json.dumps(scores, indent=2))
    summary = {e: v["results"] for e, v in scores["experiments"].items()}
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
