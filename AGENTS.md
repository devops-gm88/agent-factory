# AGENTS.md - agent-factory Rules

Public open-source repository. Never add private domains, client names, local paths, IPs, or secrets.

## Hard Rules
1. **Verify before commit or push.** Run `./scripts/check_public_safe.sh` and `./bin/selftest` and confirm both exit 0.
2. **Keep engine generic.** Deployment-specific paths, notifications, and runners belong in `factory.conf` or `loops/<name>/loop.conf`, never hardcoded in `bin/` or `scripts/`.
3. **Preserve invariants.** Keep `runs/ledger.jsonl` append-only, schedules calendar-only (no `StartInterval` or polling), and cadence declarative via `SCHEDULE`.
4. **Cross-platform CI.** Scripts must pass on macOS and Ubuntu (`ubuntu-latest`). Guard macOS-only tools like `launchctl`.
5. **Clean prose.** Keep docs and comments plain: no em dashes, no hype openers.
