#!/bin/bash
# Visible train-slice evaluator for the research gym.
#
# Mirrors scripts/evaluate.sh's artifact contract:
#   ./scripts/evaluate_train.sh <artifact.json> [more_artifacts...]
# If no artifacts are provided, all outputs/*.json files matching reference
# experiments are discovered and scored.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."

mkdir -p scoring

python -m eval.train.evaluate --output scoring/scores_train.json "$@"
