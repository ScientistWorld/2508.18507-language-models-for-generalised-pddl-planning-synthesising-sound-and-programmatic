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
  --mode policy \
  --output outputs/pilm_ferry.json
python -m method.lmplan \
  --domain data/ferry/domain.pddl \
  --train-dir data/ferry/train \
  --test-dir data/ferry/test \
  --mode value \
  --max-steps 250 \
  --output outputs/vlm_ferry.json
python -m method.lmplan \
  --domain data/ferry/domain.pddl \
  --train-dir data/ferry/train \
  --test-dir data/ferry/test \
  --mode policy_value \
  --output outputs/pilm_plus_vlm_ferry.json
bash scripts/evaluate.sh outputs/pilm_ferry.json outputs/vlm_ferry.json outputs/pilm_plus_vlm_ferry.json outputs/random_ferry.json
