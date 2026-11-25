#!/bin/bash
# Full-split evaluation (train + held-out instances of every experiment) of
# every method artifact in outputs/*.json; writes scoring/scores.json.
# Uses only code in eval/ (never method/).
#
#   bash scripts/evaluate.sh
#
# Artifact format (one file per method and experiment, any file name):
#   {"method": "<name>", "experiment": "<experiment key in scoring/reference.json>",
#    "results": {"<problem stem, e.g. p0_02>": {"plan": ["(action arg1 ...)", ...]}, ...}}
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.." || exit 1
mkdir -p scoring
PY="$(command -v python3 || command -v python)"
"$PY" -m eval.evaluate_plans --outputs outputs --output scoring/scores.json
