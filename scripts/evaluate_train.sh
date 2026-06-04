#!/bin/bash
# Visible train-slice evaluator for the research gym.
#
# Mirrors scripts/evaluate.sh's artifact contract:
#   ./scripts/evaluate_train.sh <artifact.json> [more_artifacts...]
# If no artifacts are provided, all outputs/*.json files matching reference
# experiments are discovered and scored.

set -e

cd /home/user

mkdir -p scoring

python -m eval.train.evaluate --output scoring/scores_train.json "$@"
