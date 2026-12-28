#!/bin/sh
# Run the morning job (scripts/daily_job.py: wait for the network, download the fresh MES days, then the next-morning shadow scanner) with
# launchd, the macOS scheduler, at 6:30 with catch-up runs at 9:30, 13:30 and 19:30: it runs whether or not a terminal is open, survives
# restarts, and runs at the next wake if the Mac was asleep at the time. The job is idempotent, so the catch-up runs cost nothing when the
# morning run worked. Output goes to logs/fresh_data.log; scripts/doctor.py checks it all.
#
#   scripts/schedule-fresh-data.sh install     # start (again, after changes); runs once right away
#   scripts/schedule-fresh-data.sh uninstall   # stop and remove
#   scripts/schedule-fresh-data.sh status      # state, last exit code, end of the log
set -eu

LABEL=com.mes-scanner.fresh-data
TIMES="6:30 9:30 13:30 19:30"
ROOT=$(cd "$(dirname "$0")/.." && pwd)
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
LOG="$ROOT/logs/fresh_data.log"
DOMAIN="gui/$(id -u)"

case "${1:-}" in
install)
    UV=$(command -v uv) || { echo "uv not found on PATH" >&2; exit 1; }
    mkdir -p "$ROOT/logs" "$HOME/Library/LaunchAgents"
    INTERVALS=""
    for t in $TIMES; do
        INTERVALS="$INTERVALS<dict><key>Hour</key><integer>${t%%:*}</integer><key>Minute</key><integer>${t##*:}</integer></dict>"
    done
    cat > "$PLIST" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>$LABEL</string>
    <key>ProgramArguments</key>
    <array>
        <string>/bin/sh</string>
        <string>-c</string>
        <string>cd "$ROOT" &amp;&amp; exec "$UV" run python scripts/daily_job.py</string>
    </array>
    <key>StartCalendarInterval</key><array>$INTERVALS</array>
    <key>RunAtLoad</key><true/>
    <key>StandardOutPath</key><string>$LOG</string>
    <key>StandardErrorPath</key><string>$LOG</string>
</dict>
</plist>
PLIST
    launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
    launchctl bootstrap "$DOMAIN" "$PLIST"
    echo "installed: daily at $TIMES, log: $LOG"
    ;;
uninstall)
    launchctl bootout "$DOMAIN/$LABEL" 2>/dev/null || true
    rm -f "$PLIST"
    echo "removed"
    ;;
status)
    launchctl print "$DOMAIN/$LABEL" 2>/dev/null | grep -E "^[[:space:]](state|runs|last exit code) =" || echo "not installed"
    [ -f "$ROOT/data/daily_status.json" ] && { echo "--- data/daily_status.json"; cat "$ROOT/data/daily_status.json"; echo; }
    [ -f "$ROOT/data/fresh_status.json" ] && { echo "--- data/fresh_status.json"; cat "$ROOT/data/fresh_status.json"; echo; }
    [ -f "$LOG" ] && { echo "--- end of $LOG"; tail -n 8 "$LOG"; }
    ;;
*)
    sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
    exit 1
    ;;
esac
