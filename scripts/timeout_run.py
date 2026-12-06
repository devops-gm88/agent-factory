#!/usr/bin/env python3
"""Run argv with a wall-clock timeout; inherit stdio. Exit 124 on timeout (coreutils convention)."""
import subprocess
import sys

def main() -> int:
    if len(sys.argv) < 3:
        print("usage: timeout_run.py <seconds> <argv...>", file=sys.stderr)
        return 2
    try:
        seconds = int(sys.argv[1])
    except ValueError:
        return 2
    try:
        return subprocess.run(sys.argv[2:], timeout=seconds).returncode
    except subprocess.TimeoutExpired:
        print(f"timeout_run: killed after {seconds}s", file=sys.stderr)
        return 124

if __name__ == "__main__":
    sys.exit(main())
