#!/bin/bash
# Domain-independent baseline: goal-count GBFS under the gym's fixed budget
# (10,000 state evaluations per problem), on every experiment.
#   bash scripts/baseline.sh
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."
export PYTHONHASHSEED=0
for exp in official_ferry_ipc_subset official_rovers_ipc_subset; do
  python3 -m baseline.goal_count_gbfs --experiment "$exp" --method goal_count_gbfs
done
