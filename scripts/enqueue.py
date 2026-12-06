#!/usr/bin/env python3
"""Turn a detector's exit-10 JSON into one queued finding file, or say it is unchanged.

  enqueue.py --loop links --detect runs/links/.detect.json --outdir findings/links \
             --state state/last_links.json

Prints {"written": <path|null>, "digest": <16 hex>, "findings": N, "changed": true|false}
A finding file is the ONLY input a paid run gets. No file, no spend.
"""
import argparse
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", required=True)
    ap.add_argument("--detect", required=True)
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--state", required=True)
    a = ap.parse_args()

    try:
        det = json.loads(Path(a.detect).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": f"unreadable detect output: {exc}"}))
        return 20
    findings = det.get("findings") or []
    if not findings:
        print(json.dumps({"error": "no findings in detector output"}))
        return 20

    fps = sorted({f.get("fingerprint", "") for f in findings if f.get("fingerprint")})
    digest = hashlib.sha1("|".join(fps).encode()).hexdigest()[:16]
    state = Path(a.state)
    previous = ""
    if state.is_file():
        try:
            previous = json.loads(state.read_text(encoding="utf-8")).get("digest", "")
        except (OSError, json.JSONDecodeError):
            previous = ""
    if previous == digest:
        print(json.dumps({"written": None, "digest": digest,
                          "findings": len(findings), "changed": False}))
        return 0

    outdir = Path(a.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = outdir / f"{stamp}-{digest}.json"
    envelope = {
        "envelope": {
            "loop": a.loop,
            "digest": digest,
            "created_at": stamp,
            "target": det.get("target"),
            "finding_count": len(findings),
            "severities": sorted({f.get("severity", "?") for f in findings}),
            "status": "queued",
        },
        "detector": det,
    }
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(envelope, indent=1), encoding="utf-8")
    os.chmod(tmp, 0o600)
    tmp.replace(path)
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(json.dumps({"digest": digest, "at": stamp, "path": str(path)}), encoding="utf-8")
    print(json.dumps({"written": str(path), "digest": digest,
                      "findings": len(findings), "changed": True}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
