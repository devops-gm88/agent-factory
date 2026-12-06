#!/usr/bin/env python3
"""Render a loop prompt template. Only these tokens are substituted; nothing else is interpolated."""
import argparse
import sys
from pathlib import Path

TOKENS = ("FINDING", "LOOP", "TARGET", "DIGEST", "DATE", "FACTORY")

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--template", required=True)
    ap.add_argument("--out", required=True)
    for t in TOKENS:
        ap.add_argument(f"--{t.lower()}", default="")
    a = ap.parse_args()
    text = Path(a.template).read_text(encoding="utf-8")
    for t in TOKENS:
        text = text.replace("{{" + t + "}}", getattr(a, t.lower()))
    Path(a.out).write_text(text, encoding="utf-8")
    print(len(text))
    return 0

if __name__ == "__main__":
    sys.exit(main())
