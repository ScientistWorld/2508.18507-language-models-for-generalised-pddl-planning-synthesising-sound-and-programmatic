#!/bin/bash
# Better variant (paper's strongest configuration, made per-instance): run the
# sound LM policy rollout; if it fails, fall back to the sound and complete
# two-queue GBFS (policy + value function) inside the same per-problem budget.
# Strictly at least as good as policy rollout and complete when the rollout fails.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
rt_init variant_better_portfolio
rt_in_ws env PYTHONHASHSEED=1 python -m method.rt_runner --mode portfolio --method-name lmplan_portfolio \
  --seed 0 --slice test --output outputs/lmplan_portfolio.json
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
