#!/bin/bash
# Download all data and models needed for this environment.
#
# Run on a node with internet access BEFORE building the container
# or submitting compute jobs.
#
# This script should be idempotent — safe to run multiple times.
# It should skip files that already exist.
#
# Update the storage estimate below as you add downloads.
#
# Estimated total download size: ~75 MB
# Estimated disk usage after generation: ~350 MB
#
# The small generated Ferry split is deterministic. The official LMPlan
# benchmark/program artifacts are fetched from the authors' public GitHub repo.

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."

python data/generate_ferry.py

mkdir -p data/downloads/official_lmplan method/official_generated tmp/downloads

if [ ! -d data/downloads/official_lmplan/benchmarks ]; then
  rm -rf tmp/downloads/lmplan_fetch
  git clone --depth 1 https://github.com/DillonZChen/lmplan.git tmp/downloads/lmplan_fetch
  unzip -q tmp/downloads/lmplan_fetch/benchmarks.zip -d data/downloads/official_lmplan
fi

if [ ! -d method/official_generated/out/python/lt_ipc_2023/ferry ]; then
  if [ ! -d tmp/downloads/lmplan_fetch ]; then
    git clone --depth 1 https://github.com/DillonZChen/lmplan.git tmp/downloads/lmplan_fetch
  fi
  unzip -q tmp/downloads/lmplan_fetch/results/llms_lt_ipc_23.zip -d method/official_generated
fi
