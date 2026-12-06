#!/usr/bin/env python3
"""links gate, T1 local detector. No network, no API, no writes outside stdout.

Exit 0  = clean (nothing to reason about)
Exit 10 = findings (the gate is red; escalate only if policy says so)
Exit 20 = the detector itself failed (missing root, unreadable file)

Contract: prints one JSON document on stdout. A human or a DSH prompt reads it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

REGIONS = {"nav", "header", "footer"}
EXT_SCHEMES = {"mailto", "tel", "javascript", "data", "sms", "whatsapp", "ftp"}
REF_ATTRS = {
    "a": "href", "img": "src", "script": "src", "link": "href",
    "source": "src", "video": "src", "audio": "src", "iframe": "src", "form": "action",
}


class Collector(HTMLParser):
    """Collect every internal reference with its line and its region."""

    def __init__(self, rel: str) -> None:
        super().__init__(convert_charrefs=True)
        self.rel = rel
        self.refs: list[dict] = []
        self._depth = {r: 0 for r in REGIONS}

    def _region(self) -> str:
        for r in REGIONS:                     # innermost wins; nav/header/footer are exclusive in practice
            if self._depth.get(r, 0) > 0:
                return r
        return "body"

    def handle_starttag(self, tag, attrs):
        if tag in self._depth:
            self._depth[tag] += 1
        attr = REF_ATTRS.get(tag)
        if attr:
            for name, value in attrs:
                if name == attr and value is not None:
                    line, _ = self.getpos()
                    self.refs.append(
                        {"tag": tag, "attr": name, "value": value.strip(),
                         "line": line, "region": self._region()}
                    )

    def handle_endtag(self, tag):
        if tag in self._depth and self._depth[tag] > 0:
            self._depth[tag] -= 1


def classify(value: str) -> str:
    if not value or value.startswith("#"):
        return "anchor"
    v = value.lower()
    if v.startswith("//"):
        return "external"
    scheme = urlsplit(value).scheme.lower()
    if scheme in EXT_SCHEMES:
        return "external"
    if scheme in ("http", "https"):
        return "external"
    return "internal"


def resolve(root: Path, page: Path, value: str) -> tuple[Path | None, str]:
    """Return (resolved_path, how). None means it resolved outside the root."""
    parts = urlsplit(value)
    raw = unquote(parts.path)
    if not raw:
        return page, "self"
    cand = (root / raw.lstrip("/")) if raw.startswith("/") else (page.parent / raw)
    try:
        cand = cand.resolve()
        cand.relative_to(root)
    except (ValueError, OSError):
        return None, "escapes-root"
    tries = [cand]
    if raw.endswith("/"):
        tries = [cand / "index.html"]
    elif cand.suffix == "":
        tries = [cand, cand.with_suffix(".html"), cand / "index.html"]
    for t in tries:
        try:
            if t.is_file():
                return t, "file"
        except OSError:
            continue
    return cand, "missing"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="built site root (the deployable directory)")
    ap.add_argument("--exclude", default="docs,node_modules,.git,out",
                    help="comma-separated dir names to skip. Do not skip a published section: "
                         "its outbound links disappear and the orphan check invents failures. "
                         "A skipped section that the sitemap still advertises is reported.")
    ap.add_argument("--max-findings", type=int, default=500)
    ap.add_argument("--allow-orphan", default="404.html",
                    help="comma-separated pages that are deliberately unlinked")
    a = ap.parse_args()

    root = Path(a.root).expanduser().resolve()
    if not root.is_dir():
        print(json.dumps({"error": f"not a directory: {root}", "exit": 20}))
        return 20
    skip = set(a.exclude.split(","))
    allow_orphan = set(a.allow_orphan.split(","))

    pages = sorted(
        p for p in root.rglob("*.html")
        if not skip.intersection(p.relative_to(root).parts[:-1])
    )
    # A skipped directory also loses its outbound links, which INVENTS orphans. Prove the skip is
    # safe against the site's own sitemap instead of trusting that a rule carries across projects.
    published_but_skipped: list[dict] = []
    sitemap = root / "sitemap.xml"
    if skip and sitemap.is_file():
        sm_text = sitemap.read_text(encoding="utf-8", errors="replace")
        for d in sorted(skip):
            if re.search(rf"<loc>[^<]*/{re.escape(d)}/", sm_text):
                published_but_skipped.append({
                    "kind": "excluded-but-published",
                    "severity": "high",
                    "file": "sitemap.xml",
                    "line": 1,
                    "ref": f"/{d}/",
                    "ctx": {"excluded": d,
                            "why": "the sitemap advertises this section, so skipping it hides real "
                                   "links and can invent orphans"},
                    "resolved": None,
                    "fingerprint": hashlib.sha1(f"links|{root.name}|excluded|{d}".encode()).hexdigest()[:16],
                })
    if not pages:
        print(json.dumps({"error": f"no .html under {root}", "exit": 20}))
        return 20

    findings: list[dict] = []
    linked: set[Path] = set()
    total_refs = 0

    for page in pages:
        rel = str(page.relative_to(root))
        try:
            text = page.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            print(json.dumps({"error": f"unreadable {rel}: {exc}", "exit": 20}))
            return 20
        parser = Collector(rel)
        parser.feed(text)
        for ref in parser.refs:
            kind = classify(ref["value"])
            if kind != "internal":
                continue
            total_refs += 1
            target, how = resolve(root, page, ref["value"])
            if target is not None and how == "file":
                linked.add(target)
                continue
            sev = "high" if (how == "escapes-root" or ref["region"] in REGIONS
                             or ref["tag"] in ("script", "link")) else "medium"
            key = f"{'links'}|{root.name}|broken|{rel}|{ref['value']}"
            findings.append({
                "kind": "broken-ref" if how == "missing" else "ref-escapes-root",
                "severity": sev,
                "file": rel,
                "line": ref["line"],
                "ref": ref["value"],
                "ctx": {"tag": ref["tag"], "attr": ref["attr"], "region": ref["region"]},
                "resolved": str(target) if target else None,
                "fingerprint": hashlib.sha1(key.encode()).hexdigest()[:16],
            })
            if len(findings) >= a.max_findings:
                break
        if len(findings) >= a.max_findings:
            break

    # Orphans: a real page nothing links to. index.html is the root.
    for page in pages:
        rel = page.relative_to(root)
        if rel.name == "index.html" and len(rel.parts) == 1:
            continue
        if rel.name in allow_orphan:
            continue
        if page.resolve() not in linked:
            findings.append({
                "kind": "orphan-page",
                "severity": "medium",
                "file": str(rel),
                "line": 1,
                "ref": None,
                "ctx": {"hint": "no internal link reaches this page"},
                "resolved": None,
                "fingerprint": hashlib.sha1(f"links|{root.name}|orphan|{rel}".encode()).hexdigest()[:16],
            })

    findings = published_but_skipped + findings
    counts = {"pages": len(pages), "internal_refs": total_refs, "findings": len(findings),
              "excluded_dirs": sorted(skip) if skip else [],
              "excluded_but_published": [f["ref"] for f in published_but_skipped]}
    out = {
        "loop": "links",
        "target": str(root),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "counts": counts,
        "findings": findings,
        "exit": 10 if findings else 0,
    }
    print(json.dumps(out, indent=1, sort_keys=False))
    return 10 if findings else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:                                   # noqa: BLE001 - the gate must answer, never traceback
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}", "exit": 20}))
        sys.exit(20)
