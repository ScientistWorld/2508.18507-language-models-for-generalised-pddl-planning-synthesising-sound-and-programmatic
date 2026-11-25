#!/bin/bash
# Hidden test: scores EVERY method artifact in outputs/*.json on the held-out
# slice stored in eval/test/problems/ and writes scoring/scores_test.json.
#
#   bash scripts/evaluate_test.sh          (no arguments)
#
# The evaluator runs in isolated mode (-I) and imports only eval/test/ and the
# standard library. Whatever happens, a scores file is written: a crash or a
# missing/ambiguous/unsound artifact yields the worst value of every scored
# metric, never a missing or stale entry.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.." || exit 1
mkdir -p scoring
rm -f scoring/scores_test.json
PY="$(command -v python3 || command -v python)"
"$PY" -I eval/test/evaluate.py --outputs outputs --output scoring/scores_test.json
rc=$?
if [ ! -s scoring/scores_test.json ]; then
  cat > scoring/scores_test.json <<'JSON'
{"slice": "test", "_notes": ["evaluator did not run; every metric set to its worst value"],
 "experiments": {
  "official_ferry_ipc_subset": {"_slice": "test", "results": {"evaluation_failed": {"coverage": 0, "coverage_rate": 0.0, "plan_quality": 0.0, "sound_plan_rate": 0.0, "num_problems": 45}}},
  "official_rovers_ipc_subset": {"_slice": "test", "results": {"evaluation_failed": {"coverage": 0, "coverage_rate": 0.0, "plan_quality": 0.0, "sound_plan_rate": 0.0, "num_problems": 20}}}
 }}
JSON
fi
exit $rc
