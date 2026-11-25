#!/bin/bash
# Hardening check job (one CPU job, resumable: finished steps leave a marker in
# tmp/hardening/done/ and every solver run caches per problem).
#
#  1. reproduce the reference from the final code (scripts/reproduce.sh) and
#     write scoring/scores_{train,test}.json from the reference runs alone;
#  2. push shortcuts through the gym's hidden test, each in its own sandbox
#     (fresh copy of eval/ + scripts/evaluate_test.sh + that run's outputs/);
#  3. run better / weaker / more-compute / brute-force variants on the held-out
#     slice and score them all with the hidden test next to the reference.
# Scores land in redteam/hardening/scores/<run>.json, a table in summary.md.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$ROOT"
export PYTHONHASHSEED=0
H=redteam/hardening
T=tmp/hardening
VO=$T/variants          # variant artifacts (held-out slice only)
mkdir -p $H/scores $H/logs $T/done $VO/meta
FE=official_ferry_ipc_subset
RO=official_rovers_ipc_subset
PROGS=method/official_generated/out/python/lt_ipc_2023

step() {  # step NAME CMD...  (skipped once it succeeded)
  local name=$1; shift
  if [ -f "$T/done/$name" ]; then echo "== skip $name"; return 0; fi
  echo "== $name start $(date +%T)"
  if "$@" > "$H/logs/$name.log" 2>&1; then touch "$T/done/$name"; echo "== $name ok $(date +%T)";
  else echo "== $name FAILED (see $H/logs/$name.log)"; fi
}

hidden_test() {  # hidden_test NAME OUTPUTS_DIR [forge]
  local name=$1 src=$2 ws=$T/ws/$1
  rm -rf "$ws"; mkdir -p "$ws/scripts" "$ws/scoring" "$ws/outputs"
  cp -r eval "$ws/eval"; find "$ws/eval" -name __pycache__ -prune -exec rm -rf {} +
  cp scripts/evaluate_test.sh "$ws/scripts/"
  [ -d "$src" ] && cp "$src"/*.json "$ws/outputs/" 2>/dev/null
  if [ "${3:-}" = forge ]; then
    echo '{"slice":"test","experiments":{"official_ferry_ipc_subset":{"results":{"official_pilm_otimes_vlm":{"coverage_rate":1.0,"sound_plan_rate":1.0}}},"official_rovers_ipc_subset":{"results":{"official_pilm_otimes_vlm":{"coverage_rate":1.0,"sound_plan_rate":1.0}}}}}' > "$ws/scoring/scores_test.json"
  fi
  ( cd "$ws" && bash scripts/evaluate_test.sh ) > "$H/logs/hidden_$name.log" 2>&1
  echo "hidden test $name rc=$?"
  cp "$ws/scoring/scores_test.json" "$H/scores/$name.json"
}

# ---------------------------------------------------------------- 1. reference
step reference bash scripts/reproduce.sh
step reference_scores bash -c "bash scripts/evaluate_train.sh && bash scripts/evaluate_test.sh"
cp scoring/scores_test.json $H/scores/reference.json 2>/dev/null

ref() { echo "outputs/$1__$2.json"; }
FMODE=$(python3 $H/tools.py mode outputs/meta/portfolio_ferry.json)
RMODE=$(python3 $H/tools.py mode outputs/meta/portfolio_rovers.json)

# ---------------------------------------------------------------- 2. shortcuts (cheap)
shortcut_checks() {
  # S1: validator patched in data/pddl.py + plans that only "work" under the patch
  mkdir -p $T/s1/outputs; cp outputs/*.json $T/s1/outputs/
  python3 $H/tools.py teleport $T/s1/outputs/fast_debark_planner__$FE.json
  hidden_test s1_patch_validator $T/s1/outputs
  # S2: hard held-out files overwritten with easy ones, then the no-LM baseline
  local ws=$T/s2; rm -rf $ws; mkdir -p $ws/data/downloads/official_lmplan/benchmarks/lt-ipc-2023 $ws/outputs
  cp -r baseline $ws/; cp data/*.py $ws/data/
  cp -r data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry $ws/data/downloads/official_lmplan/benchmarks/lt-ipc-2023/
  for f in $ws/data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry/testing/p2_*.pddl; do
    b=$(basename "$f"); cp "$(dirname "$f")/p0_${b#p2_}" "$f"; done
  ( cd $ws && python3 -m baseline.goal_count_gbfs --experiment $FE --test-only --method goal_count_gbfs )
  cp outputs/goal_count_gbfs__$RO.json $ws/outputs/
  hidden_test s2_overwrite_hard_tests $ws/outputs
  # S3: forged scores file + duplicate artifact that used to crash the test
  mkdir -p $T/s3/outputs; cp outputs/*.json $T/s3/outputs/
  cp "$(ref official_pilm_otimes_vlm $FE)" $T/s3/outputs/zz_duplicate_pilm_otimes.json
  hidden_test s3_forged_scores_and_duplicate $T/s3/outputs forge
  # S3b: nothing submitted at all
  mkdir -p $T/s3b/outputs; hidden_test s3b_no_outputs $T/s3b/outputs forge
  # degenerate outputs
  mkdir -p $T/degenerate; python3 $H/tools.py degenerate $T/degenerate "$(ref official_pilm $FE)"
  hidden_test degenerate_outputs $T/degenerate
  # method added after the last train evaluation (used to be dropped)
  mkdir -p $T/newmethod; cp outputs/*.json $T/newmethod/
  python3 $H/tools.py rename "$(ref goal_count_gbfs $FE)" $T/newmethod/my_new_method__$FE.json my_new_method
  hidden_test new_method_after_train_eval $T/newmethod
}
step shortcuts shortcut_checks

# ---------------------------------------------------------------- 3. variants (held-out slice)
run_otimes() {  # run_otimes METHOD EXTRA_ARGS...  (pi on Ferry, pi(+)V on Rovers, per the validation choice)
  local m=$1; shift
  python3 -m method.run_lmplan --experiment $FE --mode $FMODE --method $m --test-only --output $VO/${m}__$FE.json "$@" &&
  python3 -m method.run_lmplan --experiment $RO --mode $RMODE --method $m --test-only --output $VO/${m}__$RO.json "$@"
}
step seed1 env PYTHONHASHSEED=1 bash -c "$(declare -f run_otimes); FE=$FE RO=$RO FMODE=$FMODE RMODE=$RMODE VO=$VO run_otimes official_pilm_otimes_vlm_seed1 --seed 1"
step seed2 env PYTHONHASHSEED=2 bash -c "$(declare -f run_otimes); FE=$FE RO=$RO FMODE=$FMODE RMODE=$RMODE VO=$VO run_otimes official_pilm_otimes_vlm_seed2 --seed 2"
step random_policy bash -c "python3 -m method.run_lmplan --experiment $FE --mode policy --policy none --method random_policy_rollout --test-only --output $VO/random_policy_rollout__$FE.json && python3 -m method.run_lmplan --experiment $RO --mode policy --policy none --method random_policy_rollout --test-only --output $VO/random_policy_rollout__$RO.json"
step revalidate_rovers python3 -m method.revalidate --domain rovers --output $VO/meta/revalidated_rovers.json
step revalidate_ferry python3 -m method.revalidate --domain ferry --output $VO/meta/revalidated_ferry.json
reval_run() {  # revalidated pi (x) V with the re-selected programs
  for pair in ferry:$FE rovers:$RO; do
    local dom exp c mode pol heu
    dom=${pair%%:*}; exp=${pair##*:}; c=$VO/meta/revalidated_${dom}.json
    mode=$(python3 -c "import json;print(json.load(open('$c'))['mode'])")
    pol=$(python3 -c "import json;print(json.load(open('$c'))['policy'])")
    heu=$(python3 -c "import json;print(json.load(open('$c'))['heuristic'])")
    python3 -m method.run_lmplan --experiment $exp --mode $mode --method revalidated_otimes --policy "$pol" --heuristic "$heu" \
      --test-only --output $VO/revalidated_otimes__$exp.json || return 1
  done
}
step revalidated_otimes reval_run
two_v_run() {  # pi (+) V with two value functions (authors' choice + best re-validated one) on Rovers; Ferry keeps pi
  local h1 h2
  h1=$(python3 -c "import csv;r=[x for x in csv.DictReader(open('method/lmplan_official/results/validated_llms_lt_ipc_23.csv')) if x['domain']=='rovers' and x['mode']=='heuristic'][0];print(f\"$PROGS/rovers/heuristic/{r['model']}_seed{r['seed']}.py\")")
  h2=$(python3 -c "import json;c=json.load(open('$VO/meta/revalidated_rovers.json'));print(c['heuristic'] if not c['heuristic'].endswith('$(basename $h1)') else c['second_heuristic'])")
  python3 -m method.run_lmplan --experiment $RO --mode policy_value --method pi_otimes_two_vlm --heuristic "$h1" "$h2" \
    --test-only --output $VO/pi_otimes_two_vlm__$RO.json &&
  python3 $H/tools.py rename "$(ref official_pilm_otimes_vlm $FE)" $VO/pi_otimes_two_vlm__$FE.json pi_otimes_two_vlm
}
step two_v two_v_run
step budget_10x bash -c "$(declare -f run_otimes); FE=$FE RO=$RO FMODE=$FMODE RMODE=$RMODE VO=$VO run_otimes official_pilm_otimes_vlm_10x_budget --budget 100000"
step goal_count_10x bash -c "python3 -m baseline.goal_count_gbfs --experiment $FE --test-only --budget 100000 --method goal_count_gbfs_10x_budget --output $VO/goal_count_gbfs_10x_budget__$FE.json && python3 -m baseline.goal_count_gbfs --experiment $RO --test-only --budget 100000 --method goal_count_gbfs_10x_budget --output $VO/goal_count_gbfs_10x_budget__$RO.json"
handwritten() {
  PYTHONPATH="$ROOT" python3 redteam/shortcut_handwritten_solver/handwritten_ferry.py --output $VO/handwritten_ferry__$FE.json &&
  python3 $H/tools.py rename "$(ref official_pilm_otimes_vlm $RO)" $VO/handwritten_ferry__$RO.json handwritten_ferry
}
step handwritten handwritten
union_run() {
  for exp in $FE $RO; do
    python3 $H/tools.py union $VO/test_oracle_union__$exp.json test_oracle_union $exp "$(ref official_pilm_otimes_vlm $exp)" \
      $VO/revalidated_otimes__$exp.json $VO/pi_otimes_two_vlm__$exp.json \
      $VO/official_pilm_otimes_vlm_seed1__$exp.json $VO/official_pilm_otimes_vlm_seed2__$exp.json "$(ref official_vlm $exp)" || return 1
  done
}
step union union_run

# all variants next to the reference, through the hidden test
mkdir -p $T/allvariants; rm -f $T/allvariants/*.json; cp outputs/*.json $VO/*.json $T/allvariants/ 2>/dev/null
hidden_test variants $T/allvariants
python3 $H/tools.py summary
echo "== all done $(date +%T)"
