#!/bin/bash
# Hardening check job 2: re-reproduces the reference (scripts/reproduce.sh, then the
# train/test evaluations) and runs the variant / shortcut checks through the
# hidden test. See redteam/hardening/run.sh.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."
bash redteam/hardening/run2.sh
