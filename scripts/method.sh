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
