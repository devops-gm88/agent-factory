#!/usr/bin/env python3
"""Wrap a project's own gate command in the detector contract.

  cmd_gate.py --cwd <dir> --kind verify --label "npm run verify" -- npm run verify

Exit 0 clean / 10 findings / 20 the gate could not run. Output is one JSON document.
A non-zero command is a finding, not a harness error: a failing verify needs judgement.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
from datetime import datetime, timezone

TAIL = 40


def main() -> int:
    argv = sys.argv[1:]
    if "--" not in argv:
        print(json.dumps({"error": "usage: cmd_gate.py [opts] -- <command...>"}))
        return 20
    split = argv.index("--")
    ap = argparse.ArgumentParser()
    ap.add_argument("--cwd", required=True)
    ap.add_argument("--kind", default="verify")
    ap.add_argument("--label", default="gate command")
    ap.add_argument("--timeout", type=int, default=900)
    a = ap.parse_args(argv[:split])
    cmd = argv[split + 1:]
    if not cmd:
        print(json.dumps({"error": "empty command"}))
        return 20
    started = time.time()
    try:
        proc = subprocess.run(cmd, cwd=a.cwd, capture_output=True, text=True,
                              timeout=a.timeout, errors="replace")
    except FileNotFoundError as exc:
        print(json.dumps({"error": f"cannot run {cmd[0]}: {exc}", "exit": 20}))
        return 20
    except subprocess.TimeoutExpired:
        print(json.dumps({"error": f"timed out after {a.timeout}s", "exit": 20}))
        return 20
    out = (proc.stdout or "") + (proc.stderr or "")
    lines = [l for l in out.splitlines() if l.strip()][-TAIL:]
    findings = []
    if proc.returncode != 0:
        sig = next((l.strip() for l in reversed(lines) if l.strip()), "")
        findings.append({
            "kind": f"{a.kind}-failed",
            "severity": "high",
            "file": a.cwd,
            "line": 1,
            "ref": None,
            "ctx": {"command": " ".join(cmd), "label": a.label, "exit": proc.returncode,
                    "tail": lines[-12:]},
            "resolved": None,
            # one digest per failure signature: a changed failure re-queues, the same one dedupes
            "fingerprint": hashlib.sha1(
                f"{a.kind}|{proc.returncode}|{sig[:200]}".encode()).hexdigest()[:16],
        })
    doc = {
        "loop": a.kind,
        "target": a.cwd,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "counts": {"command_exit": proc.returncode, "duration_s": round(time.time() - started, 1),
                   "findings": len(findings)},
        "findings": findings,
        "exit": 10 if findings else 0,
    }
    print(json.dumps(doc, indent=1))
    return 10 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
