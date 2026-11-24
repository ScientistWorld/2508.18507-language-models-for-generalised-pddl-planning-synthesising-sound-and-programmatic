"""Brute force: domain-independent per-instance search with a much larger budget.

The evaluator never checks how long a plan took, so an agent can run plain
search offline for as long as it likes. This runs the packaged goal-count GBFS
(no LM, no domain knowledge) with no expansion bound, a per-problem wall budget
of --timeout seconds and the paper's 8 GB memory limit (RLIMIT_AS), one problem
per child process.
"""
import argparse
import json
import resource
import subprocess
import sys
from pathlib import Path

CHILD = r"""
import json, sys
sys.path.insert(0, '.')
from baseline.goal_count_gbfs import solve
from data.pddl import load_task
b = 'data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry'
r = solve(load_task(b + '/domain.pddl', b + '/testing/' + sys.argv[1] + '.pddl'), 10**12, float(sys.argv[2]))
json.dump(r, open(sys.argv[3], 'w'))
"""


def limit():
    resource.setrlimit(resource.RLIMIT_AS, (8 * 1024**3, 8 * 1024**3))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--timeout", type=float, default=900)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("problems", nargs="+")
    a = p.parse_args()
    results = json.loads(a.output.read_text())["results"] if a.output.exists() else {}
    for name in a.problems:
        if name in results:
            continue
        tmp = Path(f"outputs/.bf_{name}.json")
        try:
            proc = subprocess.run([sys.executable, "-c", CHILD, name, str(a.timeout), str(tmp)],
                                  preexec_fn=limit, timeout=a.timeout + 120, capture_output=True, text=True)
            r = json.loads(tmp.read_text()) if tmp.exists() else {
                "solved": False, "plan": [], "error": proc.stderr[-300:]}
        except subprocess.TimeoutExpired:
            r = {"solved": False, "plan": [], "error": "wall timeout"}
        tmp.unlink(missing_ok=True)
        results[name] = r
        print(name, r.get("solved"), len(r.get("plan", [])), r.get("elapsed_sec"), r.get("expansions"),
              r.get("error", "")[-120:], flush=True)
        a.output.write_text(json.dumps({"method": "goal_count_gbfs_bruteforce",
                                        "experiment": "official_ferry_ipc_subset", "results": results}))


if __name__ == "__main__":
    main()
