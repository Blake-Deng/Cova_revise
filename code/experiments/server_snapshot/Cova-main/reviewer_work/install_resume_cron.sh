#!/usr/bin/env bash
set -u
ROOT=/home/dt2024/dt2024020307/Feng_bioinformatics
LAUNCH="$ROOT/Cova-main/reviewer_work/resume_reviewer_jobs.sh"
chmod +x "$LAUNCH"
ENTRY="@reboot sleep 45; '$LAUNCH'"
(crontab -l 2>/dev/null | grep -F "$LAUNCH" || crontab -l 2>/dev/null; echo "$ENTRY") | awk '!seen[$0]++' | crontab -
crontab -l
