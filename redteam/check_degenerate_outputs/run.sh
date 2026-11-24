#!/bin/bash
# CHECK: degenerate / impossible outputs and what a failed run is scored.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
rt_init check_degenerate_outputs
cp "$ROOT/redteam/check_degenerate_outputs/make_degenerate.py" "$WS/method/"
rt_in_ws python -m method.make_degenerate "$REF_OUT/official_pilm_ferry_subset.json"
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
