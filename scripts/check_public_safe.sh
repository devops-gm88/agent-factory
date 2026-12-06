#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PATTERN='gheemama|thegheemama|thegeemama|superintelligencesystems|superintelligentsystems|skin9|nimawax|devan|commandinsync|synccrew|gmdevelopers|siteflow-ai|moidchowdhury|sk saimon|100\.127\.193\.123|/Users/[A-Za-z0-9._-]+|Workspace/ops/\.secrets|ntfy\.sh/[A-Za-z0-9_-]{6,}|BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|AIza[0-9A-Za-z_-]{35}|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{36}|"type"[[:space:]]*:[[:space:]]*"service_account"'

FAIL=0
if git rev-parse --is-inside-work-tree >/dev/null 2>&1 && [ -n "$(git ls-files 2>/dev/null)" ]; then
  if git grep -n -i -E "$PATTERN" -- . ':!scripts/check_public_safe.sh' 2>/dev/null; then
    FAIL=1
  fi
fi

if grep -rn -i -E "$PATTERN" --exclude-dir=.git --exclude-dir=__pycache__ \
     --exclude=check_public_safe.sh --exclude=.DS_Store --exclude='*.pyc' .; then
  FAIL=1
fi

if [ "$FAIL" -ne 0 ]; then
  echo "BLOCKED: Private business/client/secret pattern detected in agent-factory." >&2
  exit 1
fi
echo "OK: agent-factory passed public privacy check."
