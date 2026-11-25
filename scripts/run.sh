#!/bin/bash
# Reproduce the gym's reference end to end and score it:
#   baseline + paper's method on both experiments (scripts/reproduce.sh, which
#   also writes scoring/scores.json), then the train and held-out evaluations.
# Deterministic (fixed 10,000-evaluation budget, PYTHONHASHSEED=0); resumable.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."
bash scripts/reproduce.sh
bash scripts/evaluate_train.sh
bash scripts/evaluate_test.sh
