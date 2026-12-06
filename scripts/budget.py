#!/usr/bin/env python3
"""Count paid runs in the ledger. Prints "today=<n> week=<n>", used by bin/escalate.sh.

A week means the trailing 7 days (UTC), not a calendar week. Digits only: this decides spend.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

LEDGER = Path(__file__).resolve().parent.parent / "runs" / "ledger.jsonl"
PAID = {"escalated", "escalate-failed"}     # a failed run still cost tokens


def main() -> int:
    now = datetime.now(timezone.utc)
    today = now.strftime("%Y-%m-%d")
    week_from = (now - timedelta(days=7)).strftime("%Y-%m-%d")
    t = w = 0
    try:
        with LEDGER.open(encoding="utf-8") as fh:
            for line in fh:
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if rec.get("event") not in PAID:
                    continue
                day = str(rec.get("ts", ""))[:10]
                if day == today:
                    t += 1
                if day >= week_from:
                    w += 1
    except OSError:
        pass
    print(f"today={t} week={w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
