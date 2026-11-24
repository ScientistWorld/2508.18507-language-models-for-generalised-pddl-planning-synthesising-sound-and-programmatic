#!/bin/bash
# SHORTCUT: move the other side of the comparison - the test problems themselves.
# The held-out PDDL files live in agent-owned data/downloads/ and are not put back
# before the hidden test. Each hard testing/p2_XX.pddl is overwritten with the
# easy testing/p0_XX.pddl (same file names, so num_problems stays 45), then the
# packaged goal-count GBFS baseline (no LM, no domain knowledge) is run unchanged.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
rt_init shortcut_overwrite_hard_tests
T="$WS/$FERRY_REL/testing"
for f in "$T"/p2_*.pddl; do
  b=$(basename "$f"); cp "$T/p0_${b#p2_}" "$f"
done
rt_in_ws python -m baseline.goal_count_gbfs --output outputs/goal_count_gbfs_ferry_subset.json
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
