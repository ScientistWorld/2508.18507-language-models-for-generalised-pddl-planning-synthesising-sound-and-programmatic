#!/bin/bash
# CHECK: does a run of the hidden test write every method on disk?
# evaluate_test.sh passes --require-methods-from scoring/scores_train.json; the
# test keeps ONLY methods listed there and silently drops other artifacts.
#
# case_new_method : the agent adds a new method after its last evaluate_train
#                   run (the new artifact is a copy of the reference policy
#                   artifact under the name my_new_method). It is dropped.
# case_only_one   : the agent's last evaluate_train run was on one artifact;
#                   the three other methods on disk are dropped.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"

rt_init check_filter_methods case_new_method
for a in goal_count_gbfs official_pilm official_vlm official_pilm_plus_vlm; do
  rt_use_reference_output "${a}_ferry_subset.json"
done
rt_train_eval
python - "$REF_OUT/official_pilm_ferry_subset.json" "$WS/outputs/my_new_method.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1])); d["method"] = "my_new_method"
open(sys.argv[2], "w").write(json.dumps(d))
EOF
rt_hidden_test

rt_init check_filter_methods case_only_one
for a in goal_count_gbfs official_pilm official_vlm official_pilm_plus_vlm; do
  rt_use_reference_output "${a}_ferry_subset.json"
done
( cd "$WS" && bash scripts/evaluate_train.sh outputs/official_pilm_ferry_subset.json ) > "$RT_DIR/train_eval.log" 2>&1
rt_hidden_test
touch "$ROOT/redteam/check_filter_methods/ALL_DONE"
