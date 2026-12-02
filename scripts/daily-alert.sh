#!/usr/bin/env bash
# Optional: run the daily alert with Claude Code in headless mode from cron (macOS/Linux).
# Example crontab line (9:00 AM Colombia time, Monday–Friday, if the computer's clock is set to America/Bogota):
#   0 9 * * 1-5 /path/to/job-hunt-agent/scripts/daily-alert.sh
# Requires Claude Code installed and logged in. Review the permissions you grant before automating.
set -euo pipefail
cd "$(dirname "$0")/.."
claude -p "Run the job-alert skill for today. Save the alert to my-data/alerts/ and update my-data/job-history.csv." \
  >> my-data/alerts/run.log 2>&1
