#!/usr/bin/env python3
"""Append one JSON line to runs/ledger.jsonl. Every loop run and every escalation is recorded here.

  ledger.py --event findings --loop links --rc 10 --findings 3 --path findings/links/x.json

Keys come as --k=v and are stored as strings, except rc/findings/duration/bytes, stored as integers.
A ledger line is evidence: it says what ran, when, and what it returned.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

INTEGERS = {"rc", "findings", "duration", "bytes", "pages", "refs", "attempts", "exit"}
ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "runs" / "ledger.jsonl"

def main() -> int:
    args = sys.argv[1:]
    if not args:
        print("usage: ledger.py --event <name> [--k=v ...]", file=sys.stderr)
        return 2
    rec: dict = {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    i = 0
    while i < len(args):
        a = args[i]
        if not a.startswith("--"):
            return 2
        if "=" in a:
            k, v = a[2:].split("=", 1)
            i += 1
        else:
            k = a[2:]
            v = args[i + 1]
            i += 2
        rec[k] = int(v) if k in INTEGERS and v.lstrip("-").isdigit() else v
    line = json.dumps(rec, separators=(",", ":"), ensure_ascii=False)
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return 0

if __name__ == "__main__":
    sys.exit(main())
