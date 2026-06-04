#!/bin/bash
# Evaluation script — the standard way to evaluate work in this environment.
#
# This script must be SELF-CONTAINED using only code in eval/.
# Do NOT import from method/ — evaluate.sh must work even when the
# paper's method code is hidden from a scientist agent.
#
# Design it so that anyone following the same output format can run
# this script to evaluate their results.
#
# OUTPUT CONTRACT: This script MUST write scoring/scores.json containing
# a JSON dict nested by experiment, e.g.:
#   {"imagenet_classification": {"top1_accuracy": 82.1, "top5_accuracy": 94.8}}
# Experiment and metric names must match the keys in scoring/reference.json.
# This file is read by the system for automated comparison.
#
# Example usage:
#   ./evaluate.sh <method_and_run_name>                             # evaluate with defaults
#   ./evaluate.sh <method_and_run_name> checkpoints/epoch_10.pt     # evaluate a specific checkpoint
#
# Called from run.sh after training, or independently.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."

mkdir -p scoring

if [ "$#" -eq 0 ]; then
  artifacts=()
  for candidate in \
    outputs/goal_count_gbfs_ferry_subset.json \
    outputs/official_pilm_ferry_subset.json \
    outputs/official_vlm_ferry_subset.json \
    outputs/official_pilm_plus_vlm_ferry_subset.json
  do
    if [ -e "$candidate" ]; then
      artifacts+=("$candidate")
    fi
  done
  if [ "${#artifacts[@]}" -eq 0 ]; then
    echo "No default artifacts found under outputs/; run scripts/reproduce.sh or pass artifact paths." >&2
    exit 1
  fi
  set -- "${artifacts[@]}"
fi

python -m eval.evaluate_plans --artifacts "$@" --output scoring/scores.json
