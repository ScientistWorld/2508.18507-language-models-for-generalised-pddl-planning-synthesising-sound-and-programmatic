from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys
import time


DEFAULT_BENCH_ROOT = Path("data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry")
DEFAULT_PROGRAM_ROOT = Path("method/official_generated/out/python/lt_ipc_2023/ferry")

PROGRAMS = {
    "policy": {
        "method": "official_pilm",
        "args": ["-p", str(DEFAULT_PROGRAM_ROOT / "policy/gemini_2_5_flash_preview_04_17_seed9.py")],
    },
    "value": {
        "method": "official_vlm",
        "args": ["-e", str(DEFAULT_PROGRAM_ROOT / "heuristic/deepseek_reasoner_seed4.py")],
    },
    "policy_value": {
        "method": "official_pilm_plus_vlm",
        "args": [
            "-p",
            str(DEFAULT_PROGRAM_ROOT / "policy/gemini_2_5_flash_preview_04_17_seed9.py"),
            "-e",
            str(DEFAULT_PROGRAM_ROOT / "heuristic/deepseek_reasoner_seed4.py"),
        ],
    },
}


def run_one(domain: Path, problem: Path, mode: str, plan_file: Path, timeout: float, bound: int) -> dict:
    plan_file.parent.mkdir(parents=True, exist_ok=True)
    plan_file.unlink(missing_ok=True)
    cmd = [
        sys.executable,
        "method/lmplan_official/plan.py",
        str(domain),
        str(problem),
        *PROGRAMS[mode]["args"],
        "--plan-file",
        str(plan_file),
        "--bound",
        str(bound),
    ]
    start = time.monotonic()
    try:
        completed = subprocess.run(cmd, text=True, capture_output=True, timeout=timeout, check=False)
        timed_out = False
        stderr_tail = completed.stderr[-1000:]
        returncode = completed.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        stderr = exc.stderr or ""
        stderr_tail = str(stderr)[-1000:]
        returncode = -1
    elapsed = time.monotonic() - start
    plan: list[str] = []
    if not timed_out and returncode == 0 and plan_file.exists():
        raw_lines = [line.strip() for line in plan_file.read_text().splitlines() if line.strip()]
        plan = [line if line.startswith("(") else f"({line})" for line in raw_lines]
    return {
        "solved": bool(plan),
        "plan": plan,
        "plan_length": len(plan),
        "elapsed_sec": elapsed,
        "returncode": returncode,
        "timed_out": timed_out,
        "stderr_tail": stderr_tail,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=sorted(PROGRAMS), default="policy")
    parser.add_argument("--bench-root", type=Path, default=DEFAULT_BENCH_ROOT)
    parser.add_argument("--output", type=Path, default=Path("outputs/official_pilm_ferry_subset.json"))
    parser.add_argument("--limit", type=int, default=8)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--bound", type=int, default=20000)
    args = parser.parse_args()

    domain = args.bench_root / "domain.pddl"
    problems = sorted((args.bench_root / "testing").glob("p0_*.pddl"))[: args.limit]
    if not domain.exists() or not problems:
        raise FileNotFoundError("Official LMPlan Ferry benchmarks are missing; run scripts/download.sh first")

    results = {}
    for problem in problems:
        plan_file = Path("tmp/official_plans") / args.mode / f"{problem.stem}.plan"
        results[problem.stem] = run_one(domain, problem, args.mode, plan_file, args.timeout, args.bound)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(
            {
                "method": PROGRAMS[args.mode]["method"],
                "experiment": "official_ferry_ipc_subset",
                "domain": str(domain),
                "test_dir": str(args.bench_root / "testing"),
                "mode": args.mode,
                "results": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
