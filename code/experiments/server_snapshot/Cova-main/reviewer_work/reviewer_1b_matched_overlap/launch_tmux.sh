#!/usr/bin/env bash
set -euo pipefail
TASK_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export PATH=/home/toolkit/local/bin:/usr/local/bin:/usr/bin:/bin:$PATH
SESSION=reviewer1b_matched
mkdir -p "$TASK_DIR/logs"
if [ -s "$TASK_DIR/full/complete.json" ]; then
  echo "Reviewer 1(b) queue already completed: $TASK_DIR/full/complete.json"
  exit 0
fi
if [ ! -s "$TASK_DIR/smoke/complete.json" ]; then
  echo "Smoke completion is required before launching the full queue" >&2
  exit 1
fi
if tmux has-session -t "$SESSION" 2>/dev/null; then
  if [ "$(tmux list-panes -t "$SESSION" -F '#{pane_dead}')" = 1 ]; then
    tmux respawn-pane -t "$SESSION" "bash '$TASK_DIR/run_detached.sh'"
    echo "Restarted stopped queue: $SESSION"
  else
    echo "Session already running: $SESSION"
  fi
  exit 0
fi
tmux new-session -d -s "$SESSION" "bash '$TASK_DIR/run_detached.sh'"
tmux set-option -t "$SESSION" remain-on-exit on
tmux list-panes -t "$SESSION" -F '#{session_name} pid=#{pane_pid} dead=#{pane_dead} command=#{pane_current_command}'
