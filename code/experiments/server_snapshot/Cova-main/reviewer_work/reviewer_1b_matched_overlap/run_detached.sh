#!/usr/bin/env bash
set -euo pipefail
TASK_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "$TASK_DIR/logs"
bash "$TASK_DIR/run_queue.sh" --mode full --jobs 12 2>&1 | tee -a "$TASK_DIR/logs/full_queue.log"
