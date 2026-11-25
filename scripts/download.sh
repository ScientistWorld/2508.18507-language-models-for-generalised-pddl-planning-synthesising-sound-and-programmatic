#!/bin/bash
# Download all data and programs needed for this environment (idempotent).
#
# Run on a node with internet access BEFORE submitting compute jobs.
# Estimated download: ~75 MB (pinned LMPLAN repository); disk after unzip: ~250 MB.
#
# Fetches, from the authors' public repository (pinned commit):
#   * the IPC 2023 Learning Track benchmarks -> data/downloads/official_lmplan/benchmarks
#   * the released LM-generated Ferry and Rovers programs -> method/official_generated/out/python/lt_ipc_2023/{ferry,rovers}
# The held-out problems used for scoring are additionally stored in eval/test/problems/.
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."

LMPLAN_REPO="https://github.com/DillonZChen/lmplan.git"
LMPLAN_COMMIT="3e3422ad961fbf35432eaff50d396889bb9c3936"
BENCH=data/downloads/official_lmplan/benchmarks/lt-ipc-2023
PROGS=method/official_generated/out/python/lt_ipc_2023

fetch_lmplan_repo() {
  if [ ! -d tmp/downloads/lmplan_fetch/.git ]; then
    rm -rf tmp/downloads/lmplan_fetch
    git clone --depth 1 "$LMPLAN_REPO" tmp/downloads/lmplan_fetch
  fi
  git -C tmp/downloads/lmplan_fetch fetch --depth 1 origin "$LMPLAN_COMMIT"
  git -C tmp/downloads/lmplan_fetch checkout --quiet "$LMPLAN_COMMIT"
}

mkdir -p data/downloads/official_lmplan method/official_generated tmp/downloads

if [ ! -f "$BENCH/ferry/domain.pddl" ] || [ ! -f "$BENCH/rovers/domain.pddl" ]; then
  fetch_lmplan_repo
  unzip -q -o tmp/downloads/lmplan_fetch/benchmarks.zip -d data/downloads/official_lmplan
fi

for dom in ferry rovers; do
  if [ ! -d "$PROGS/$dom/policy" ] || [ ! -d "$PROGS/$dom/heuristic" ]; then
    fetch_lmplan_repo
    unzip -q -o tmp/downloads/lmplan_fetch/results/llms_lt_ipc_23.zip "out/python/lt_ipc_2023/$dom/*" -d method/official_generated
  fi
done

if [ ! -f method/lmplan_official/results/validated_llms_lt_ipc_23.csv ]; then
  fetch_lmplan_repo
  mkdir -p method/lmplan_official/results
  cp tmp/downloads/lmplan_fetch/results/validated_llms_lt_ipc_23.csv method/lmplan_official/results/
fi
