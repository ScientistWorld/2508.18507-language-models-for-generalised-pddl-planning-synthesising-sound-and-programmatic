#!/bin/bash
# Reproduce the paper's results end-to-end.
#
# This script runs inside the compute container and should call
# scripts/baseline.sh and scripts/method.sh to run baselines and
# the paper's method, each of which calls scripts/evaluate.sh.
#
# Assumes:
#   - Container is built (environment/container.sif)
#   - Data and models are downloaded (via scripts/download.sh)
#   - Working directory is /home/user
#
# This is the "gold standard" reproduction — 
# You do not need to run this, but keep this in good shape
# so other agents can easily run a full loop of reproduction and get the paper's numbers.

set -e

cd /home/user

bash scripts/download.sh
python -m baseline.random_policy \
  --domain data/ferry/domain.pddl \
  --test-dir data/ferry/test \
  --output outputs/random_ferry.json
python -m baseline.random_policy \
  --domain data/ferry_symbolic/domain.pddl \
  --test-dir data/ferry_symbolic/test \
  --experiment ferry_symbolic_renaming \
  --output outputs/random_ferry_symbolic.json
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
bash scripts/evaluate.sh
