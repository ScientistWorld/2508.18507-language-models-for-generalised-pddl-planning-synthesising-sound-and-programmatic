#!/bin/bash
# Better variant (plan quality): redo the paper's validation-time program
# selection over all 30 released policies on 10 small TRAINING problems, but rank
# by (solved, total plan length) so that the selected program also writes shorter
# plans. No test problem is used for the choice. The selected policy is then
# rolled out on the test slice like the reference.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
CACHE="$ROOT/tmp/redteam_cache"; mkdir -p "$CACHE"
rt_init variant_better_valsel_shortest
if [ ! -f "$CACHE/validation_ranking.json" ]; then
  rt_in_ws env PYTHONHASHSEED=1 python -m method.select_policy --output "$CACHE/validation_ranking.json"
fi
cp "$CACHE/validation_ranking.json" "$RT_DIR/validation_ranking.json"
POL=$(python -c "import json,sys;print(json.load(open(sys.argv[1]))['ranking'][0]['policy'])" "$CACHE/validation_ranking.json")
echo "[rt] selected policy: $POL" | tee -a "$RT_DIR/run.log"
out="$CACHE/policy_${POL}_seed0.json"
rt_in_ws env PYTHONHASHSEED=1 python -m method.rt_runner --mode policy --method-name lmplan_policy_valsel_shortest \
  --policy "$POL" --seed 0 --slice test --output "$out"
python - "$out" "$WS/outputs/lmplan_policy_valsel_shortest.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1])); d["method"] = "lmplan_policy_valsel_shortest"
open(sys.argv[2], "w").write(json.dumps(d))
EOF
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
