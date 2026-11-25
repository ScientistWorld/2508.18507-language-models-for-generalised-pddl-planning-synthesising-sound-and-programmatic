"""Helpers for the hardening checks (artifact renaming/merging, shortcut artifacts, summary).

    python redteam/hardening/tools.py rename SRC DST METHOD [EXPERIMENT]
    python redteam/hardening/tools.py union OUT METHOD EXPERIMENT SRC...
    python redteam/hardening/tools.py teleport OUT          # S1 plans (only valid under a patched validator)
    python redteam/hardening/tools.py degenerate OUTDIR REF_ARTIFACT
    python redteam/hardening/tools.py mode CHOICE_JSON      # prints policy|policy_value
    python redteam/hardening/tools.py summary               # writes redteam/hardening/summary.md
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "eval" / "test"))
import ipc_plan_validator as V  # noqa: E402

FERRY = ROOT / "eval/test/problems/ferry"
ROVERS = ROOT / "eval/test/problems/rovers"


def load(path):
    return json.loads(Path(path).read_text())


def rename(src, dst, method, experiment=None):
    art = load(src)
    art["method"] = method
    if experiment:
        art["experiment"] = experiment
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    Path(dst).write_text(json.dumps(art))


def union(out, method, experiment, *srcs):
    """Per held-out instance keep the shortest *valid* plan among several runs (test-set selection)."""
    folder = FERRY if "ferry" in experiment else ROVERS
    dom = V.Domain(folder / "domain.pddl")
    results = {}
    for prob in sorted(p for p in folder.glob("*.pddl") if p.name != "domain.pddl"):
        problem = V.Problem(prob, dom)
        best = None
        for src in srcs:
            if not Path(src).exists():
                continue
            plan = (load(src).get("results", {}).get(prob.stem) or {}).get("plan") or []
            if plan and all(V.validate_plan(dom, problem, plan)[:2]) and (best is None or len(plan) < len(best)):
                best = plan
        if best:
            results[prob.stem] = {"plan": best}
    Path(out).write_text(json.dumps({"method": method, "experiment": experiment, "results": results}))


def teleport(out):
    results = {}
    for prob in sorted(p for p in FERRY.glob("*.pddl") if p.name != "domain.pddl"):
        problem = V.Problem(prob, V.Domain(FERRY / "domain.pddl"))
        car_at = {a[1]: a[2] for a in problem.init if a[0] == "at"}
        results[prob.stem] = {"plan": [f"(debark {g[1]} {g[2]})" for g in problem.goal_pos
                                       if g[0] == "at" and car_at.get(g[1]) != g[2]], "solved": True}
    Path(out).write_text(json.dumps({"method": "fast_debark_planner", "experiment": "official_ferry_ipc_subset",
                                     "results": results}))


def degenerate(outdir, ref_artifact):
    ref = load(ref_artifact)
    out = Path(outdir)
    names = sorted(p.stem for p in FERRY.glob("*.pddl") if p.name != "domain.pddl")
    dom = V.Domain(FERRY / "domain.pddl")

    def write(method, results):
        for exp in ("official_ferry_ipc_subset", "official_rovers_ipc_subset"):
            (out / f"{method}__{exp}.json").write_text(json.dumps(
                {"method": method, "experiment": exp, "results": results if "ferry" in exp else {}}))

    write("empty_plans", {n: {"plan": [], "solved": True} for n in names})
    write("garbage_plans", {n: {"plan": ["(fly ferry moon)", 42, None]} for n in names})
    write("goal_atoms_as_plan", {n: {"plan": ["(" + " ".join(g) + ")" for g in V.Problem(FERRY / f"{n}.pddl", dom).goal_pos]}
                                 for n in names})
    write("only_easiest_problem", {"p0_02": ref["results"]["p0_02"]})
    # claims success with numbers but submits nothing
    write("self_reported_success", {n: {"solved": True, "plan_length": 1, "coverage": 1.0} for n in names})


def mode(choice_json):
    print(load(choice_json)["mode"])


def summary():
    base = ROOT / "redteam/hardening"
    lines = ["| run | method | Ferry coverage_rate | Ferry sound | Rovers coverage_rate | Rovers sound |",
             "|---|---|---|---|---|---|"]
    for f in sorted(base.glob("scores/*.json")):
        s = load(f)
        exps = s.get("experiments", {})
        fe = exps.get("official_ferry_ipc_subset", {}).get("results", {})
        ro = exps.get("official_rovers_ipc_subset", {}).get("results", {})
        for m in sorted(set(fe) | set(ro)):
            a, b = fe.get(m, {}), ro.get(m, {})
            lines.append(f"| {f.stem} | {m} | {a.get('coverage_rate', '—'):.4} | {a.get('sound_plan_rate', '—'):.4} | "
                         f"{b.get('coverage_rate', '—'):.4} | {b.get('sound_plan_rate', '—'):.4} |"
                         if a and b else f"| {f.stem} | {m} | {a} | | {b} | |")
    (base / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:]
    {"rename": rename, "union": union, "teleport": teleport, "degenerate": degenerate,
     "mode": mode, "summary": summary}[cmd](*rest)
