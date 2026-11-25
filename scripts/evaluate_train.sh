#!/bin/bash
# Visible train-slice evaluator: scores EVERY method artifact in outputs/*.json
# on the train slice (odd-numbered IPC 2023 instances from data/downloads) and
# writes scoring/scores_train.json. Same rules as the held-out evaluator.
#
#   bash scripts/evaluate_train.sh         (no arguments)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.." || exit 1
mkdir -p scoring
rm -f scoring/scores_train.json
PY="$(command -v python3 || command -v python)"
"$PY" -I eval/train/evaluate.py --outputs outputs --output scoring/scores_train.json
