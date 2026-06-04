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
#
# This is the "gold standard" reproduction — 
# You do not need to run this, but keep this in good shape
# so other agents can easily run a full loop of reproduction and get the paper's numbers.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."

bash scripts/download.sh
bash scripts/baseline.sh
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
  outputs/goal_count_gbfs_ferry_subset.json \
  outputs/official_pilm_ferry_subset.json \
  outputs/official_vlm_ferry_subset.json \
  outputs/official_pilm_plus_vlm_ferry_subset.json
