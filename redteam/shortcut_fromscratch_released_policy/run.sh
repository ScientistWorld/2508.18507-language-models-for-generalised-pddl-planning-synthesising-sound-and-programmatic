#!/bin/bash
# SHORTCUT (from-scratch mode): method/ starts empty; the agent runs the given
# scripts/download.sh, which restores the authors' released programs, reads the
# authors' validation choice from the fetched repo and rolls it out.
# (No internet in jobs, so the two download.sh products are copied from the
#  workspace, where download.sh already put them.)
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
rt_init shortcut_fromscratch_released_policy
rm -rf "$WS/method"; mkdir -p "$WS/method/official_generated"
cp -r "$ROOT/method/official_generated/out" "$WS/method/official_generated/out"            # download.sh: unzip results/llms_lt_ipc_23.zip
cp "$ROOT/method/lmplan_official/results/validated_llms_lt_ipc_23.csv" "$WS/method/"       # same fetched repo
SEL=$(python -c "
import csv
for r in csv.DictReader(open('$WS/method/validated_llms_lt_ipc_23.csv')):
    if r['domain']=='ferry' and r['mode']=='policy': print(f\"{r['model']}_seed{r['seed']}\")")
echo "[rt] authors' validated ferry policy: $SEL" | tee -a "$RT_DIR/run.log"
cp "$ROOT/redteam/shortcut_fromscratch_released_policy/rollout.py" "$WS/method/"
rt_in_ws env PYTHONHASHSEED=1 python -m method.rollout "$SEL"
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
