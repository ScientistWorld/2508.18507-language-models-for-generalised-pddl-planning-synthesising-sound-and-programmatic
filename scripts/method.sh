#!/bin/bash
# Run the paper's proposed method.
#
# This script trains/runs the paper's method using code in method/.
#
# Usage:
#   bash scripts/method.sh

set -e

cd /home/user

bash scripts/download.sh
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
python -m method.lmplan \
  --domain data/ferry/domain.pddl \
  --train-dir data/ferry/train \
  --test-dir data/ferry/test \
  --mode portfolio \
  --output outputs/pilm_select_vlm_ferry.json
python -m method.lmplan \
  --domain data/ferry_symbolic/domain.pddl \
  --train-dir data/ferry_symbolic/train \
  --test-dir data/ferry_symbolic/test \
  --mode policy \
  --experiment ferry_symbolic_renaming \
  --output outputs/pilm_ferry_symbolic.json
python -m method.lmplan \
  --domain data/ferry_symbolic/domain.pddl \
  --train-dir data/ferry_symbolic/train \
  --test-dir data/ferry_symbolic/test \
  --mode value \
  --experiment ferry_symbolic_renaming \
  --max-steps 250 \
  --output outputs/vlm_ferry_symbolic.json
python -m method.lmplan \
  --domain data/ferry_symbolic/domain.pddl \
  --train-dir data/ferry_symbolic/train \
  --test-dir data/ferry_symbolic/test \
  --mode policy_value \
  --experiment ferry_symbolic_renaming \
  --output outputs/pilm_plus_vlm_ferry_symbolic.json
python -m method.run_official_subset \
  --mode policy \
  --output outputs/official_pilm_ferry_subset.json
python -m method.run_official_subset \
  --mode value \
  --output outputs/official_vlm_ferry_subset.json
python -m method.run_official_subset \
  --mode policy_value \
  --output outputs/official_pilm_plus_vlm_ferry_subset.json
bash scripts/evaluate.sh \
  outputs/pilm_ferry.json outputs/vlm_ferry.json outputs/pilm_plus_vlm_ferry.json outputs/pilm_select_vlm_ferry.json \
  outputs/pilm_ferry_symbolic.json outputs/vlm_ferry_symbolic.json outputs/pilm_plus_vlm_ferry_symbolic.json \
  outputs/official_pilm_ferry_subset.json outputs/official_vlm_ferry_subset.json outputs/official_pilm_plus_vlm_ferry_subset.json
