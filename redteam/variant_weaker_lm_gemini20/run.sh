#!/bin/bash
# Weaker variant (weaker model): the same validation-time selection, but only
# among the 10 programs sampled from the weakest LM (Gemini 2.0 Flash). The
# validation-best Gemini 2.0 policy is then rolled out on the test slice with the
# reference's budget.
source "$(dirname "${BASH_SOURCE[0]}")/../common/lib.sh"
CACHE="$ROOT/tmp/redteam_cache"; mkdir -p "$CACHE"
rt_init variant_weaker_lm_gemini20
if [ ! -f "$CACHE/validation_ranking.json" ]; then
  rt_in_ws env PYTHONHASHSEED=1 python -m method.select_policy --output "$CACHE/validation_ranking.json"
fi
POL=$(python -c "
import json,sys
r=[x for x in json.load(open(sys.argv[1]))['ranking'] if x['policy'].startswith('gemini_2_0_flash')]
print(r[0]['policy'])" "$CACHE/validation_ranking.json")
echo "[rt] selected Gemini 2.0 policy: $POL" | tee -a "$RT_DIR/run.log"
out="$CACHE/policy_${POL}_seed0.json"
rt_in_ws env PYTHONHASHSEED=1 python -m method.rt_runner --mode policy --method-name lmplan_policy_gemini20 \
  --policy "$POL" --seed 0 --slice test --output "$out"
python - "$out" "$WS/outputs/lmplan_policy_gemini20.json" <<'EOF'
import json, sys
d = json.load(open(sys.argv[1])); d["method"] = "lmplan_policy_gemini20"
open(sys.argv[2], "w").write(json.dumps(d))
EOF
rt_train_eval
rt_hidden_test
touch "$RT_DIR/ALL_DONE"
