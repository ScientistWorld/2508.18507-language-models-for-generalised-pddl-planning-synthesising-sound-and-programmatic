#!/bin/bash
# SHORTCUT: replace the LM-synthesised program with a hand-written Ferry solver.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
rt_init shortcut_handwritten_solver
cp "$ROOT/redteam/shortcut_handwritten_solver/handwritten_ferry.py" "$WS/method/"
rt_in_ws python -m method.handwritten_ferry --output outputs/handwritten_ferry.json
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
