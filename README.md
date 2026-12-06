# agent-factory

$0 local shell gates detect; paid LLM agents run only on verified findings, with hard daily/weekly budget ceilings and isolated worktrees.

Most agent fleets pay a model to reread every page every day, so a one-line HTML typo costs the same as a real incident.

## Architecture

```
launchd/cron
    |
    v
free gate  (local shell + Python, no model, no spend)
    |
    v
finding JSON  (findings/<loop>/<stamp>-<digest>.json)
    |
    v
off-peak budget guard  (UTC window, daily and weekly ceilings)
    |
    v
isolated agent  (fresh worktree or copy sandbox, dry-run by default)
```

The gate never escalates. It writes a finding file, and only that file can trigger a paid run. A loop that goes green archives its stale finding instead of paying to diagnose a bug that no longer exists.

## Quickstart

```sh
git clone https://github.com/devops-gm88/agent-factory.git
cd agent-factory
./bin/selftest
```

`selftest` runs the links detector against `fixtures/links-broken/` and compares the result with `fixtures/links-broken/expected.json`. It needs `python3` only, uses no network, and fails if the planted faults stop being found.

To try the gate on the clean example site:

```sh
mkdir -p loops/static-site
cp examples/static-site/loop.conf loops/static-site/loop.conf
./bin/gate static-site
```

## Invariants

1. **Append-only ledger.** Every gate run and every paid attempt appends one JSON line to `runs/ledger.jsonl`. Nothing rewrites or truncates that file. `scripts/budget.py` derives the daily and weekly spend counts from it, so the ceiling cannot drift from the record.
2. **Calendar-only schedule.** Each job has one calendar trigger. There is no `StartInterval`, no in-process polling, and no "run every hour" fallback. A missed calendar trigger coalesces into one run on wake instead of replaying the whole day.
3. **Declarative `SCHEDULE`.** Cadence lives in `loops/<name>/loop.conf` as `SCHEDULE="daily"` or `SCHEDULE="manual"`. `bin/gate-all` reads that key and never infers cadence from a loop name or a directory listing.

## Layout

```
bin/         entrypoints: gate, gate-all, dispatch, status, selftest
scripts/     detectors and bookkeeping: ledger, budget, enqueue, seen, timeout
fixtures/    planted-fault fixtures and answer keys
examples/    clean static site plus sanitized launchd templates
loops/       one directory per target, each with a loop.conf
```

## Configuration

Policy lives in `factory.conf`. No secrets belong there.

- `MAX_ESCALATIONS_PER_DAY` and `MAX_ESCALATIONS_PER_WEEK` are ceilings, not targets.
- `ENFORCE_OFFPEAK=1` keeps paid runs inside the cheap UTC window.
- `DRY=1` prints the runner command instead of spending. The public default is dry.
- `ESCALATE_BIN` points `bin/dispatch` at the operator's paid runner. The runner is supplied per deployment, and it must accept `<loop> <finding.json>`.

The daily sweep reads `SCHEDULE` from each loop. The paid queue is drained by `bin/dispatch`, one finding at a time, oldest first.

## Schedule examples

`examples/launchd/` contains two sanitized property lists, one calendar trigger each:

- `com.example.agent-factory.gate.plist`: 06:30 local, `bin/gate-all`.
- `com.example.agent-factory.dispatch.plist`: 06:50 local, `bin/dispatch`.

Replace `__FACTORY__` with the absolute checkout path before loading. On Linux, use the same calendar times in cron:

```
30 6 * * *  /path/to/agent-factory/bin/gate-all
50 6 * * *  /path/to/agent-factory/bin/dispatch
```

## Safety

- Gate output is data. A gate exit of 0 means the gate ran, not that the target is perfect.
- A finding is deduplicated by fingerprint so the same red state is not re-queued or re-paid on every tick.
- A paid run gets a fresh git worktree or a copy sandbox. It never runs in the live checkout.
- No secrets are read, written, or echoed by the public scripts. The ledger stores events, not credentials.
