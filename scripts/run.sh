#!/bin/bash
# TEMPORARY (redteam iteration): run the bundled redteam job. Restored with git afterwards.
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${SCRIPT_DIR}/.."
bash redteam/run_all.sh
