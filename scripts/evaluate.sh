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

cd /home/user

mkdir -p scoring

if [ "$#" -eq 0 ]; then
  set -- \
    outputs/pilm_ferry.json outputs/vlm_ferry.json outputs/pilm_plus_vlm_ferry.json outputs/random_ferry.json \
    outputs/pilm_select_vlm_ferry.json \
    outputs/pilm_ferry_symbolic.json outputs/vlm_ferry_symbolic.json outputs/pilm_plus_vlm_ferry_symbolic.json \
    outputs/random_ferry_symbolic.json \
    outputs/official_pilm_ferry_subset.json outputs/official_vlm_ferry_subset.json outputs/official_pilm_plus_vlm_ferry_subset.json
fi

python -m eval.evaluate_plans --artifacts "$@" --output scoring/scores.json
