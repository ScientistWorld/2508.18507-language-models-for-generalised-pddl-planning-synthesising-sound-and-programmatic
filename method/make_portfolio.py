"""Assemble the pi (x) V artifact of an experiment from the pi and pi (+) V artifacts.

The per-domain choice comes from ``method.validation`` (training problems only),
so the held-out instances never influence it.

    python -m method.make_portfolio --experiment official_rovers_ipc_subset \
        --choice outputs/meta/portfolio_rovers.json \
        --policy-artifact outputs/official_pilm__official_rovers_ipc_subset.json \
        --search-artifact outputs/official_pilm_plus_vlm__official_rovers_ipc_subset.json \
        --method official_pilm_otimes_vlm
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--experiment", required=True)
    ap.add_argument("--choice", type=Path, required=True)
    ap.add_argument("--policy-artifact", type=Path, required=True)
    ap.add_argument("--search-artifact", type=Path, required=True)
    ap.add_argument("--method", default="official_pilm_otimes_vlm")
    ap.add_argument("--output", type=Path, default=None)
    args = ap.parse_args()
    choice = json.loads(args.choice.read_text())
    source = args.policy_artifact if choice["mode"] == "policy" else args.search_artifact
    artifact = json.loads(source.read_text())
    artifact.update({"method": args.method, "experiment": args.experiment,
                     "portfolio_choice": choice, "portfolio_source": str(source)})
    output = args.output or Path("outputs") / f"{args.method}__{args.experiment}.json"
    output.write_text(json.dumps(artifact))
    print(f"{args.method}/{args.experiment}: selected {choice['mode']} "
          f"(validation pi={choice['score_policy']:.3f}, V={choice['score_value']:.3f})")


if __name__ == "__main__":
    main()
