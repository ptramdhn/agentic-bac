#!/usr/bin/env bash
# Restart the OWASP Juice Shop target with a FRESH database.
#
# WHY: the audit performs destructive probes (e.g. DELETE). Without a reset, later runs
# run out of deletable records and a true positive degrades into a false negative.
# Juice Shop re-creates its schema on every start (sequelize.sync({force:true})), so a
# clean stop+start is enough.
#
# USAGE (used by multi_run_eval.py --restart-cmd):
#   python multi_run_eval.py --runs 3 --restart-cmd "bash restart_target.sh"
#
# This script is TARGET-SPECIFIC (Juice Shop) and lives OUTSIDE the audit engine, so the
# engine itself stays target-agnostic.
set -u

JUICE_DIR="/d/ADITYA PUTRA/MyProjects/juice-shop/juice-shop_20.2.0"
PORT=3000

echo "[restart_target] stopping Juice Shop (port $PORT)..."
# Kill any node process serving build/app.js (Windows via PowerShell from Git Bash).
powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" | Where-Object { \$_.CommandLine -like '*build/app.js*' } | ForEach-Object { Stop-Process -Id \$_.ProcessId -Force }" >/dev/null 2>&1

# Wait for the port to free up.
for _ in $(seq 1 15); do
  if ! netstat -ano 2>/dev/null | grep -q ":$PORT .*LISTENING"; then break; fi
  sleep 1
done

echo "[restart_target] starting Juice Shop (fresh DB)..."
cd "$JUICE_DIR" || exit 1
# Detach so the parent (multi_run_eval) is not blocked.
nohup node build/app.js > /tmp/juice_restart.log 2>&1 &
echo "[restart_target] launched (pid $!)"
