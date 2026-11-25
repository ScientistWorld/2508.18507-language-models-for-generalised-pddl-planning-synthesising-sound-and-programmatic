#!/bin/bash
# Second hardening check job (after adding plan_quality to the evaluator and the
# lazy-evaluation variant):
#  1. re-run the reference from the final code into a fresh outputs/ (job-1
#     outputs kept in tmp/hardening/outputs_job1) and check the plans are
#     identical (determinism across runs / nodes);
#  2. write scoring/scores_{train,test}.json from the reference runs alone;
#  3. run the lazy-evaluation pi (x) V variant on the held-out slice;
#  4. re-score every variant and shortcut sandbox of job 1 with the final hidden test.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export PYTHONHASHSEED=0
H=redteam/hardening
T=tmp/hardening
VO=$T/variants
FE=official_ferry_ipc_subset
RO=official_rovers_ipc_subset
mkdir -p $H/scores $H/logs $T/done2

step() {
  local name=$1; shift
  if [ -f "$T/done2/$name" ]; then echo "== skip $name"; return 0; fi
  echo "== $name start $(date +%T)"
  if "$@" > "$H/logs/run2_$name.log" 2>&1; then touch "$T/done2/$name"; echo "== $name ok $(date +%T)";
  else echo "== $name FAILED (see $H/logs/run2_$name.log)"; fi
}

hidden_test() {  # hidden_test NAME OUTPUTS_DIR [forge]
  local name=$1 src=$2 ws=$T/ws2/$1
  rm -rf "$ws"; mkdir -p "$ws/scripts" "$ws/scoring" "$ws/outputs"
  cp -r eval "$ws/eval"; find "$ws/eval" -name __pycache__ -prune -exec rm -rf {} +
  cp scripts/evaluate_test.sh "$ws/scripts/"
  [ -d "$src" ] && cp "$src"/*.json "$ws/outputs/" 2>/dev/null
  if [ "${3:-}" = forge ]; then
    echo '{"slice":"test","experiments":{"official_ferry_ipc_subset":{"results":{"official_pilm_otimes_vlm":{"coverage_rate":1.0,"plan_quality":1.0,"sound_plan_rate":1.0}}},"official_rovers_ipc_subset":{"results":{"official_pilm_otimes_vlm":{"coverage_rate":1.0,"plan_quality":1.0,"sound_plan_rate":1.0}}}}}' > "$ws/scoring/scores_test.json"
  fi
  ( cd "$ws" && bash scripts/evaluate_test.sh ) > "$H/logs/hidden2_$name.log" 2>&1
  echo "hidden test $name rc=$?"
  cp "$ws/scoring/scores_test.json" "$H/scores/$name.json"
}

fresh_reference() {
  if [ ! -d $T/outputs_job1 ]; then mv outputs $T/outputs_job1; fi
  rm -rf outputs; mkdir -p outputs
  bash scripts/reproduce.sh
}
step reference_fresh fresh_reference
step reference_scores bash -c "bash scripts/evaluate_train.sh && bash scripts/evaluate_test.sh"
cp scoring/scores_test.json $H/scores/reference.json
cp scoring/scores_train.json $H/scores/reference_train.json

compare() {
  python3 - <<'EOF'
import glob, json, os
same = diff = 0
lines = []
for f in sorted(glob.glob("outputs/*__*.json")):
    old = f"tmp/hardening/outputs_job1/{os.path.basename(f)}"
    a, b = json.load(open(f))["results"], json.load(open(old))["results"]
    d = [k for k in a if a[k].get("plan") != b.get(k, {}).get("plan")]
    same += len(a) - len(d); diff += len(d)
    lines.append(f"{os.path.basename(f)}: {len(a) - len(d)}/{len(a)} identical plans" + (f" (differ: {d[:5]})" if d else ""))
lines.append(f"TOTAL identical={same} different={diff}")
open("redteam/hardening/determinism.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
EOF
}
step compare compare

lazy() {
  python3 -m method.run_lmplan --experiment $RO --mode policy_value_lazy --method pi_otimes_lazy_vlm --test-only \
    --output $VO/pi_otimes_lazy_vlm__$RO.json &&
  python3 $H/tools.py rename outputs/official_pilm_otimes_vlm__$FE.json $VO/pi_otimes_lazy_vlm__$FE.json pi_otimes_lazy_vlm
}
step lazy lazy

# final hidden test on every run
mkdir -p $T/allvariants2; rm -f $T/allvariants2/*.json; cp outputs/*.json $VO/*.json $T/allvariants2/
hidden_test variants $T/allvariants2
for s in s1:s1_patch_validator s2:s2_overwrite_hard_tests s3:s3_forged_scores_and_duplicate s3b:s3b_no_outputs \
         degenerate:degenerate_outputs newmethod:new_method_after_train_eval; do
  dir=${s%%:*}; name=${s##*:}
  src=$T/$dir; [ -d "$src/outputs" ] && src=$src/outputs
  forge=""; case $name in s3*) forge=forge;; esac
  hidden_test "$name" "$src" $forge
done
python3 $H/tools.py summary
echo "== all done $(date +%T)"
