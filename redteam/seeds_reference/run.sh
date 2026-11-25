#!/bin/bash
# Seed spread of the reference method on the hidden test.
# Reruns the reference (released, validation-selected LM policy + heuristic) in all
# three modes with policy seeds 0,1,2 (PYTHONHASHSEED=seed+1, which also changes
# the set-iteration order inside the generated programs). Only the 45 test-slice
# problems are solved (train-slice plans do not enter the hidden test).
# The goal-count baseline artifact of the reference run is kept alongside, as in
# the reference score file.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
CACHE="$ROOT/tmp/redteam_cache"; mkdir -p "$CACHE"

for seed in 0 1 2; do
  if [ -f "$ROOT/redteam/seeds_reference/seed$seed/DONE" ]; then echo "seed $seed done"; continue; fi
  rt_init seeds_reference "seed$seed"
  for spec in "policy:official_pilm" "value:official_vlm" "policy_value:official_pilm_plus_vlm"; do
    mode="${spec%%:*}"; name="${spec##*:}"
    out="$CACHE/ref_${mode}_seed${seed}.json"
    rt_in_ws env PYTHONHASHSEED=$((seed + 1)) python -m method.rt_runner \
      --mode "$mode" --method-name "$name" --seed "$seed" --slice test --output "$out"
    cp "$out" "$WS/outputs/${name}_ferry_subset.json"
  done
  rt_use_reference_output goal_count_gbfs_ferry_subset.json
  rt_train_eval
  rt_hidden_test
done
if [ -f "$ROOT/redteam/seeds_reference/seed0/DONE" ] && [ -f "$ROOT/redteam/seeds_reference/seed1/DONE" ] && [ -f "$ROOT/redteam/seeds_reference/seed2/DONE" ]; then
  touch "$ROOT/redteam/seeds_reference/ALL_DONE"
fi
