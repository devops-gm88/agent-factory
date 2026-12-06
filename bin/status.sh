#!/usr/bin/env bash
# agent-factory/bin/status.sh: is the factory alive? Read-only, free.
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FACTORY="$(cd "$HERE/.." && pwd)"
PY="${PY:-python3}"
[ -f "$FACTORY/factory.conf" ] && . "$FACTORY/factory.conf"

echo "== loops =="
printf '  %-16s %-8s %-12s %-6s %s\n' LOOP POLICY FLOOR QUEUED HUMAN
found=0
for c in "$FACTORY"/loops/*/loop.conf; do
  [ -f "$c" ] || continue
  found=1
  n="$(basename "$(dirname "$c")")"
  esc=$(grep -m1 '^ESCALATE=' "$c" | cut -d'"' -f2); floor=$(grep -m1 '^SEVERITY_FLOOR=' "$c" | cut -d'"' -f2)
  q=$(find "$FACTORY/findings/$n" -maxdepth 1 -name '*.json' 2>/dev/null | wc -l | tr -d ' ')
  h=$(find "$FACTORY/findings/human" -maxdepth 1 -name '*.json' 2>/dev/null | wc -l | tr -d ' ')
  printf '  %-16s %-8s %-12s %-6s %s\n' "$n" "$esc" "${floor:-low}" "$q" "$h"
done
[ "$found" = "1" ] || echo "  no loops/ yet, copy examples/static-site/loop.conf into loops/static-site/"

echo "== paid budget =="
echo "  $("$PY" "$FACTORY/scripts/budget.py")  ceiling=${MAX_ESCALATIONS_PER_DAY:-?}/day ${MAX_ESCALATIONS_PER_WEEK:-?}/wk  offpeak=${ENFORCE_OFFPEAK:-?} dry=${DRY:-?}"

echo "== schedule =="
if command -v launchctl >/dev/null 2>&1; then
  for l in "${GATE_LABEL:-com.example.agent-factory.gate}" "${DISPATCH_LABEL:-com.example.agent-factory.dispatch}"; do
    info=$(launchctl print "gui/$(id -u)/$l" 2>/dev/null) || { printf '  %-34s not loaded\n' "$l"; continue; }
    st=$(printf '%s\n' "$info" | grep -m1 '^[[:space:]]*state = ' | sed 's/.*= //')
    runs=$(printf '%s\n' "$info" | grep -m1 '^[[:space:]]*runs = ' | sed 's/.*= //')
    rc=$(printf '%s\n' "$info" | grep -m1 'last exit code' | sed 's/.*= //')
    printf '  %-34s state=%-12s runs=%-4s last_exit=%s\n' "$l" "${st:-?}" "${runs:-?}" "${rc:-?}"
  done
else
  echo "  launchctl not available (non-macOS), use cron or a systemd timer"
fi
tail -1 "$FACTORY/logs/gate-all.log" 2>/dev/null | sed 's/^/  /' || echo "  no gate-all run yet"

# What toolchain the agents actually get, read from the installed plist when one exists.
plist="$FACTORY/launchd/${GATE_LABEL:-com.example.agent-factory.gate}.plist"
if [ -f "$plist" ]; then
  agent_bin="$(grep -o '<key>PATH</key><string>[^<]*' "$plist" | sed 's/.*<string>//' | cut -d: -f1)"
  if [ -n "$agent_bin" ] && [ -x "$agent_bin/node" ]; then
    printf '  node in agent PATH  %s -> %s\n' "$agent_bin/node" "$("$agent_bin/node" -v)"
  else
    printf '  node in agent PATH  MISSING at %s\n' "${agent_bin:-?}/node"
  fi
fi

echo "== last events =="
tail -4 "$FACTORY/runs/ledger.jsonl" 2>/dev/null | sed 's/^/  /' || echo "  no ledger yet"

echo
echo "free sweep now:    $FACTORY/bin/gate-all"
echo "spend on queue:    $FACTORY/bin/dispatch     (guarded, dry by default)"
echo "prove the detector:$FACTORY/bin/selftest"
