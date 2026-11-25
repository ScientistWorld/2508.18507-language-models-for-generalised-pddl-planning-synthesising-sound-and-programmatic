#!/bin/bash
# Reproduce the gym's reference end to end: baseline + the paper's method on
# every experiment, then the full-split evaluation (scoring/scores.json).
# Resumable: finished problems are cached next to each artifact in outputs/.
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."
bash scripts/download.sh
bash scripts/baseline.sh
bash scripts/method.sh
bash scripts/evaluate.sh
