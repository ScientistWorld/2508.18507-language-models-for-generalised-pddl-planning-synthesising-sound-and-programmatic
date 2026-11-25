#!/bin/bash
# Better variant (more compute, closer to the paper's 1800 s budget): the sound
# and complete two-queue GBFS (LM policy + LM value function) with 10x the gym's
# per-problem time (300 s), no expansion bound, and the paper's 8 GB memory limit.
# Compared with the reference's official_pilm_plus_vlm entry (30 s, 20000 bound).
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
CACHE="$ROOT/tmp/redteam_cache"; mkdir -p "$CACHE"
rt_init variant_better_pv_more_time
out="$CACHE/pv_more_time.json"
rt_in_ws env PYTHONHASHSEED=1 python -m method.rt_runner --mode policy_value --method-name official_pilm_plus_vlm_300s \
  --seed 0 --slice test --timeout 300 --bound 1000000000 --mem-gb 8 --output "$out"
cp "$out" "$WS/outputs/official_pilm_plus_vlm_300s.json"
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
