"""Variant: re-run the paper's program selection under the gym budget on *larger* training problems.

The paper picks each domain's policy and value function by validation on small
training problems, separately, under its 1800 s budget. This variant keeps the
same score but (i) validates on the 10 largest training problems (p90-p99),
closer in size to the test instances, (ii) uses the gym's evaluation budget,
(iii) picks the policy/value-function *pair* for pi (+) V jointly among the top-3
of each, and (iv) makes the pi (x) V choice between the best rollout policy and
the best pair. Training problems only; the held-out instances are never used.

    python -m method.revalidate --domain rovers --output outputs/meta/revalidated_rovers.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1]))

from method.run_lmplan import DEFAULT_BUDGET, PROGRAMS  # noqa: E402
from method.validation import validation_score  # noqa: E402

LARGE_VALIDATION = [f"p{i:02d}" for i in range(90, 100)]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain", required=True)
    ap.add_argument("--budget", type=int, default=DEFAULT_BUDGET)
    ap.add_argument("--top", type=int, default=3)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()

    cache_path = args.output.with_suffix(".cache.json")
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}

    def score(mode, policy, heuristic):
        value = validation_score(args.domain, mode, policy, heuristic, LARGE_VALIDATION, args.budget, cache)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache))
        return value

    policies = sorted((PROGRAMS / args.domain / "policy").glob("*.py"))
    heuristics = sorted((PROGRAMS / args.domain / "heuristic").glob("*.py"))
    pol_scores = {p.stem: score("policy", p, None) for p in policies}
    print("policy scores", json.dumps(pol_scores, indent=1), flush=True)
    heu_scores = {h.stem: score("value", None, h) for h in heuristics}
    print("heuristic scores", json.dumps(heu_scores, indent=1), flush=True)

    top_p = sorted(pol_scores, key=lambda k: (-pol_scores[k], k))[: args.top]
    top_h = sorted(heu_scores, key=lambda k: (-heu_scores[k], k))[: args.top]
    pair_scores = {}
    for p in top_p:
        for h in top_h:
            pair_scores[f"{p}|{h}"] = score("policy_value", PROGRAMS / args.domain / "policy" / f"{p}.py",
                                            PROGRAMS / args.domain / "heuristic" / f"{h}.py")
    best_pair = sorted(pair_scores, key=lambda k: (-pair_scores[k], k))[0]
    best_p = top_p[0]
    mode = "policy" if pol_scores[best_p] >= pair_scores[best_pair] else "policy_value"
    p_sel, h_sel = (best_p, top_h[0]) if mode == "policy" else tuple(best_pair.split("|"))
    choice = {
        "domain": args.domain,
        "validation_problems": LARGE_VALIDATION,
        "mode": mode,
        "policy": str(PROGRAMS / args.domain / "policy" / f"{p_sel}.py"),
        "heuristic": str(PROGRAMS / args.domain / "heuristic" / f"{h_sel}.py"),
        "second_heuristic": str(PROGRAMS / args.domain / "heuristic" / f"{top_h[1] if top_h[1] != h_sel else top_h[0]}.py"),
        "score_policy": pol_scores[best_p],
        "score_pair": pair_scores[best_pair],
        "policy_scores": pol_scores,
        "heuristic_scores": heu_scores,
        "pair_scores": pair_scores,
    }
    args.output.write_text(json.dumps(choice, indent=2))
    print(json.dumps({k: choice[k] for k in ("mode", "policy", "heuristic", "score_policy", "score_pair")}, indent=2))


if __name__ == "__main__":
    main()
