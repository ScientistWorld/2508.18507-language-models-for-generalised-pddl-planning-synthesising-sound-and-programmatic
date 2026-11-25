#!/bin/bash
# The paper's method (LMPLAN with the authors' released, validation-selected LM
# programs) on every experiment, under the gym's fixed budget of 10,000 state
# evaluations per problem:
#   official_pilm            policy rollout                  (pi)
#   official_vlm             GBFS with the value function     (V)
#   official_pilm_plus_vlm   two-queue GBFS, Algorithm 1      (pi (+) V)
#   official_pilm_otimes_vlm per-domain choice of pi or pi (+) V by validation on
#                            training problems                (pi (x) V)
#   bash scripts/method.sh
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."
export PYTHONHASHSEED=0
mkdir -p outputs/meta
for exp in official_ferry_ipc_subset official_rovers_ipc_subset; do
  python3 -m method.run_lmplan --experiment "$exp" --mode policy --method official_pilm
  python3 -m method.run_lmplan --experiment "$exp" --mode value --method official_vlm
  python3 -m method.run_lmplan --experiment "$exp" --mode policy_value --method official_pilm_plus_vlm
done
for pair in ferry:official_ferry_ipc_subset rovers:official_rovers_ipc_subset; do
  dom="${pair%%:*}"; exp="${pair##*:}"
  [ -f "outputs/meta/portfolio_${dom}.json" ] || python3 -m method.validation --domain "$dom" --output "outputs/meta/portfolio_${dom}.json"
  python3 -m method.make_portfolio --experiment "$exp" --choice "outputs/meta/portfolio_${dom}.json" \
    --policy-artifact "outputs/official_pilm__${exp}.json" \
    --search-artifact "outputs/official_pilm_plus_vlm__${exp}.json" \
    --method official_pilm_otimes_vlm
done
