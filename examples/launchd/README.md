# launchd examples

Two agents, one calendar trigger each. The gate runs the free sweep; dispatch drains the queue through the budget guard. Both are sanitized: `__FACTORY__` is a placeholder, not a real home directory.

## Install

```sh
mkdir -p "$HOME/Library/LaunchAgents" logs
sed "s|__FACTORY__|$PWD|g" \
  examples/launchd/com.example.agent-factory.gate.plist \
  > "$HOME/Library/LaunchAgents/com.example.agent-factory.gate.plist"
plutil -lint "$HOME/Library/LaunchAgents/com.example.agent-factory.gate.plist"
launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/com.example.agent-factory.gate.plist"
```

Repeat for `com.example.agent-factory.dispatch.plist`. To reload after an edit:

```sh
launchctl bootout "gui/$(id -u)/com.example.agent-factory.gate" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$HOME/Library/LaunchAgents/com.example.agent-factory.gate.plist"
```

## Check

```sh
./bin/status.sh
launchctl print "gui/$(id -u)/com.example.agent-factory.gate"
```

`factory.conf` defaults to `DRY=1`, so the dispatch agent prints the paid command instead of spending. Set `DRY=0` only after the gate queue and the budget guard are proven on your own machine.

On Linux, use cron with the same two calendar times; `launchctl` is not available there and `bin/status.sh` reports its absence without failing.
