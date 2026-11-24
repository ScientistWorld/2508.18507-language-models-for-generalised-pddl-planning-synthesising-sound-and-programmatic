#!/bin/bash
# Weaker variant, key idea removed: the LM-generated policy is replaced by a
# uniformly random choice among applicable actions. Same sound rollout, same
# cycle termination, same 30 s / 20000-step budget as the reference.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
rt_init variant_weaker_random_policy
rt_in_ws python -m method.rt_runner --mode random --method-name random_policy_rollout \
  --seed 0 --slice test --output outputs/random_policy_rollout.json
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
