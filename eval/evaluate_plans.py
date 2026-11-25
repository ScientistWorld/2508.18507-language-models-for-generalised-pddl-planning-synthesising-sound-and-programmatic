"""Full-split evaluator behind ``scripts/evaluate.sh`` (writes ``scoring/scores.json``).

Scores every artifact in ``outputs/*.json`` on *all* problems of each experiment
(train slice + held-out slice, read from ``data/downloads``) with the same
rules as the slice evaluators. This file is for comparing a full run with the
paper; the ranked numbers come from ``scripts/evaluate_train.sh`` and
``scripts/evaluate_test.sh``.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "train"))

import evaluate as slice_eval  # noqa: E402  (eval/train/evaluate.py)

_ALL = [f"{i:02d}" for i in range(1, 31)]
slice_eval.SLICE = "all"
slice_eval.EXPERIMENTS = {
    "official_ferry_ipc_subset": ("ferry", [f"{t}_{i}" for t in ("p0", "p1", "p2") for i in _ALL]),
    "official_rovers_ipc_subset": ("rovers", [f"p0_{i}" for i in _ALL] + [f"p1_{i:02d}" for i in range(1, 11)]),
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--outputs", default="outputs")
    ap.add_argument("--output", default="scoring/scores.json")
    args = ap.parse_args()
    try:
        scores = slice_eval.evaluate(Path(args.outputs))
    except Exception as exc:
        traceback.print_exc()
        scores = slice_eval.failure_scores([], repr(exc))
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    Path(args.output).write_text(json.dumps(scores, indent=2))
    print(json.dumps({e: v["results"] for e, v in scores["experiments"].items()}, indent=2))


if __name__ == "__main__":
    main()
