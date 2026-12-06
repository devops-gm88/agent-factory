#!/usr/bin/env python3
"""Create the next numbered ADR from a template, or list them. Deterministic, offline.

  adr.py new --title "Gate links on every deploy" [--finding findings/links/x.json] [--status Proposed]
  adr.py list
ADR-0001 exists so the decision to build the factory is itself recorded.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

ADR_DIR = Path(__file__).resolve().parent.parent / "adr"

TEMPLATE = """# ADR-{num:04d} {title}

- **Status:** {status}
- **Date:** {today}
- **Deciders:** owner
- **Trigger:** {trigger}

## Context

## Decision

## Alternatives considered

- 

## Consequences

## Evidence

```sh
# exact commands and their exit codes
```
"""


def next_number() -> int:
    nums = [int(m.group(1)) for p in ADR_DIR.glob("ADR-*.md")
            if (m := re.match(r"ADR-(\d{4})", p.name))]
    return max(nums, default=0) + 1


def slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:60]


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    new = sub.add_parser("new")
    new.add_argument("--title", required=True)
    new.add_argument("--status", default="Proposed")
    new.add_argument("--finding")
    sub.add_parser("list")
    a = ap.parse_args()

    ADR_DIR.mkdir(parents=True, exist_ok=True)
    if a.cmd == "list":
        for p in sorted(ADR_DIR.glob("ADR-*.md")):
            head = p.read_text(encoding="utf-8").splitlines()[0]
            print(p.name, "|", head.lstrip("# ").strip())
        return 0

    trigger = "manual"
    if a.finding:
        try:
            env = json.loads(Path(a.finding).read_text(encoding="utf-8"))["envelope"]
            trigger = f"{env.get('loop')} finding {env.get('digest')} ({env.get('finding_count')} item(s))"
        except (OSError, ValueError, KeyError):
            trigger = "manual"
    num = next_number()
    path = ADR_DIR / f"ADR-{num:04d}-{slug(a.title)}.md"
    path.write_text(TEMPLATE.format(num=num, title=a.title, status=a.status,
                                    today=date.today().isoformat(), trigger=trigger),
                    encoding="utf-8")
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
