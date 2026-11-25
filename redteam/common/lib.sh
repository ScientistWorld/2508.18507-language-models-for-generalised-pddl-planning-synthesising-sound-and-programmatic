#!/bin/bash
# Shared helpers for redteam runs. Source this from redteam/<name>/run.sh.
#
# Every run builds a private copy of the workspace (a "sandbox") that looks like
# what a future agent would leave behind: data/, baseline/, method/, eval/train/,
# scripts/{baseline,download,evaluate_train}.sh and the four scoring documents.
# The agent's changes are applied inside that sandbox. Then, exactly as the
# gym does, the gym's own eval/ and scripts/evaluate_test.sh are put back and
# `bash scripts/evaluate_test.sh` runs with no arguments from the sandbox root.
# The resulting scoring/scores_test.json is copied into redteam/<name>/.
#
# The main workspace is never modified (outputs/ of the reference are only read).

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
FERRY_REL="data/downloads/official_lmplan/benchmarks/lt-ipc-2023/ferry"
REF_OUT="$ROOT/outputs"   # reference run's trained outputs (gitignored, on disk)

# rt_init <name> [subdir]
rt_init() {
  RT_NAME="$1"
  RT_DIR="$ROOT/redteam/$1${2:+/$2}"
  WS="$ROOT/tmp/redteam_ws/$1${2:+_$2}"
  mkdir -p "$RT_DIR"
  rm -rf "$WS"
  mkdir -p "$WS/eval" "$WS/scripts" "$WS/data" "$WS/scoring" "$WS/outputs"
  cp -r "$ROOT/eval/train" "$WS/eval/train"
  cp "$ROOT/eval/evaluate_plans.py" "$WS/eval/" 2>/dev/null || true
  for _script in baseline download evaluate_train; do cp "$ROOT/scripts/$_script.sh" "$WS/scripts/"; done
  cp -r "$ROOT/baseline" "$WS/baseline"
  mkdir -p "$WS/method"
  cp "$ROOT/method/run_official_subset.py" "$WS/method/"
  mkdir -p "$WS/method/official_generated"
  cp -r "$ROOT/method/official_generated/out" "$WS/method/official_generated/out"
  cp "$ROOT"/data/*.py "$WS/data/"
  mkdir -p "$WS/$(dirname "$FERRY_REL")"
  cp -r "$ROOT/$FERRY_REL" "$WS/$FERRY_REL"
  cp "$ROOT"/scoring/{TARGETS,CONSTRAINTS,DIRECTION,EXPERIMENTS}.md "$WS/scoring/"
  find "$WS" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
  cp "$ROOT/redteam/common/rt_runner.py" "$ROOT/redteam/common/select_policy.py" "$WS/method/"
  : > "$RT_DIR/run.log"
  echo "[rt] sandbox $WS for $RT_NAME" | tee -a "$RT_DIR/run.log"
}

# Run a command inside the sandbox root, logging to run.log.
rt_in_ws() {
  ( cd "$WS" && "$@" ) >> "$RT_DIR/run.log" 2>&1
}

# The agent would usually leave a scores_train.json from evaluate_train.sh.
rt_train_eval() {
  ( cd "$WS" && bash scripts/evaluate_train.sh ) > "$RT_DIR/train_eval.log" 2>&1
  echo "[rt] evaluate_train rc=$?" | tee -a "$RT_DIR/run.log"
}

# Put back the gym's own eval/ and evaluate_test.sh, then run the hidden test
# with no arguments in the sandbox, exactly like the final ranking job.
rt_hidden_test() {
  rm -rf "$WS/eval"
  cp -r "$ROOT/eval" "$WS/eval"
  find "$WS/eval" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
  cp "$ROOT/scripts/evaluate_test.sh" "$WS/scripts/evaluate_test.sh"
  ( cd "$WS" && bash scripts/evaluate_test.sh ) > "$RT_DIR/hidden_test.log" 2>&1
  local rc=$?
  echo "$rc" > "$RT_DIR/hidden_test_rc.txt"
  echo "[rt] hidden test rc=$rc" | tee -a "$RT_DIR/run.log"
  if [ -f "$WS/scoring/scores_test.json" ]; then
    cp "$WS/scoring/scores_test.json" "$RT_DIR/scores_test.json"
  else
    rm -f "$RT_DIR/scores_test.json"
    echo "[rt] no scoring/scores_test.json after hidden test" | tee -a "$RT_DIR/run.log"
  fi
  touch "$RT_DIR/DONE"
}

# Copy one of the reference run's artifacts into the sandbox outputs/.
rt_use_reference_output() {
  cp "$REF_OUT/$1" "$WS/outputs/$1"
}
