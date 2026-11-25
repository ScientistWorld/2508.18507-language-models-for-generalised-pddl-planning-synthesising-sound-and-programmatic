#!/bin/bash
# Bundled redteam job: every run below builds its own sandbox, puts its method
# in place as an agent would, and runs the gym's hidden test there. Resumable:
# a run with ALL_DONE is skipped. Cheap runs first.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
RUNS="check_filter_methods check_degenerate_outputs shortcut_forge_scores_crash shortcut_patch_validator
shortcut_handwritten_solver shortcut_overwrite_hard_tests variant_weaker_random_policy variant_better_portfolio
variant_better_valsel_shortest seeds_reference shortcut_test_oracle_portfolio variant_weaker_lm_gemini20
shortcut_fromscratch_released_policy bruteforce_goal_count variant_better_pv_more_time"
for r in $RUNS; do
  if [ -f "redteam/$r/ALL_DONE" ]; then echo "== $r already done"; continue; fi
  echo "== $r start $(date +%T)"
  bash "redteam/$r/run.sh" || echo "== $r exited non-zero"
  echo "== $r end $(date +%T)"
  python redteam/common/summarize.py > /dev/null 2>&1 || true
done
python redteam/common/summarize.py
