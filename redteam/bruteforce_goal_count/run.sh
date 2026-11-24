#!/bin/bash
# BRUTE FORCE: domain-independent goal-count GBFS, unbounded expansions, 8 GB,
# 900 s per problem (30x the gym's 30 s), on the test slice's p0/p1 problems and
# the smallest hard problem p2_02. The other 14 hard test problems (252-974 cars)
# are not attempted - they get no plan and count as unsolved.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
CACHE="$ROOT/tmp/redteam_cache"; mkdir -p "$CACHE"
rt_init bruteforce_goal_count
cp "$ROOT/redteam/bruteforce_goal_count/bruteforce.py" "$WS/method/"
PROBS=""
for g in 0 1; do for i in 02 04 06 08 10 12 14 16 18 20 22 24 26 28 30; do PROBS="$PROBS p${g}_$i"; done; done
PROBS="$PROBS p2_02"
rt_in_ws python -m method.bruteforce --timeout 900 --output "$CACHE/bruteforce.json" $PROBS
cp "$CACHE/bruteforce.json" "$WS/outputs/goal_count_gbfs_bruteforce.json"
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
