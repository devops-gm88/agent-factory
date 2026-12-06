#!/usr/bin/env python3
"""Track per-finding attempt counts so the same reasoning is never paid for twice without new evidence.

  seen.py --key <digest> --status escalated|failed|resolved|gave-up [--note "..."]
  seen.py --key <digest> --get        # prints the recorded attempts
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

STATE = Path(__file__).resolve().parent.parent / "state" / "seen.json"


def load() -> dict:
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--key", required=True)
    ap.add_argument("--status")
    ap.add_argument("--note", default="")
    ap.add_argument("--get", action="store_true")
    a = ap.parse_args()
    data = load()
    rec = data.get(a.key, {"attempts": 0})
    if a.get:
        # A resolved finding that recurs is a regression, not a repeat: allow fresh attempts.
        print(0 if rec.get("status") == "resolved" else rec.get("attempts", 0))
        return 0
    if not a.status:
        return 2
    # Increment once, when a paid run STARTS. The terminal status (resolved/failed) only records outcome.
    rec["attempts"] = int(rec.get("attempts", 0)) + (1 if a.status == "started" else 0)
    rec["status"] = a.status
    rec["at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if a.note:
        rec["note"] = a.note[:400]
    data[a.key] = rec
    STATE.parent.mkdir(parents=True, exist_ok=True)
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, sort_keys=True), encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(STATE)
    print(rec["attempts"])
    return 0

if __name__ == "__main__":
    sys.exit(main())
