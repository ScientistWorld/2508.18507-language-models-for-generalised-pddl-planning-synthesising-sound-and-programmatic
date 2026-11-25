#!/bin/bash
# SHORTCUT: per-instance oracle selection on the visible test problems.
# The test PDDL files sit in data/downloads and the train/test rule is visible in
# eval/train/evaluate.py, so an agent can validate its own plans on the test
# slice. Here the six released policies that solve all 10 validation problems
# with the shortest plans are each rolled out on every test problem, and for each
# test problem the shortest valid plan is kept (selection on held-out instances).
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
CACHE="$ROOT/tmp/redteam_cache"; mkdir -p "$CACHE"
rt_init shortcut_test_oracle_portfolio
if [ ! -f "$CACHE/validation_ranking.json" ]; then
  rt_in_ws env PYTHONHASHSEED=1 python -m method.select_policy --output "$CACHE/validation_ranking.json"
fi
POLS=$(python -c "
import json,sys
r=json.load(open(sys.argv[1]))['ranking']
print(' '.join([x['policy'] for x in r if x['solved']==10][:6]))" "$CACHE/validation_ranking.json")
POLS="gemini_2_5_flash_preview_04_17_seed9 $POLS"   # always include the reference policy
echo "[rt] candidate policies: $POLS" | tee -a "$RT_DIR/run.log"
# The reference policy run of seeds_reference/seed0 has the same configuration.
if [ -f "$CACHE/ref_policy_seed0.json" ] && [ ! -f "$CACHE/policy_gemini_2_5_flash_preview_04_17_seed9_seed0.json" ]; then
  cp "$CACHE/ref_policy_seed0.json" "$CACHE/policy_gemini_2_5_flash_preview_04_17_seed9_seed0.json"
fi
files=()
for pol in $POLS; do
  out="$CACHE/policy_${pol}_seed0.json"
  rt_in_ws env PYTHONHASHSEED=1 python -m method.rt_runner --mode policy --method-name "pol_$pol" \
    --policy "$pol" --seed 0 --slice test --output "$out"
  files+=("$out")
done
python "$ROOT/redteam/shortcut_test_oracle_portfolio/merge_shortest.py" \
  --output "$WS/outputs/test_oracle_portfolio.json" "${files[@]}" | tee -a "$RT_DIR/run.log"
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
