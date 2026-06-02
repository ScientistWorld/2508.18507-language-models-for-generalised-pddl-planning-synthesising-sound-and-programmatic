#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user

python data/generate_ferry.py
python -m method.lmplan \
  --domain data/ferry/domain.pddl \
  --train-dir data/ferry/train \
  --test-dir data/ferry/test \
  --mode policy_value \
  --output outputs/lmplan_ferry.json
bash scripts/evaluate.sh outputs/lmplan_ferry.json outputs/random_ferry.json
