#!/bin/bash
# Held-out test-slice evaluator for the research gym.
#
# Mirrors scripts/evaluate.sh's artifact contract:
#   ./scripts/evaluate_test.sh <artifact.json> [more_artifacts...]
# If scoring/scores_train.json exists, this scores the same experiment/method
# entries on the held-out slice and writes scoring/scores_test.json.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."

mkdir -p scoring

python -m eval.test.evaluate \
  --output scoring/scores_test.json \
  --require-methods-from scoring/scores_train.json \
  "$@"
