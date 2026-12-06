#!/usr/bin/env python3
"""Sitemap <-> source route check for the Next.js apps. No build, no network.

  detect_routes.py --app <project dir>

Every route in public/sitemap.xml must have a page source, and every static page source should be in
the sitemap. Dynamic segments ([slug]) are reported once and never guessed. Exit 0 / 10 / 20.
"""
import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--app", required=True)
    ap.add_argument("--ignore", default="login,dashboard,settings,onboarding,reset-password,"
                                       "admin,account,api,bridge,auth,signup,sign-in",
                    help="comma-separated route prefixes that are app surface, not SEO pages")
    a = ap.parse_args()
    app = Path(a.app).expanduser().resolve()
    sm = app / "public" / "sitemap.xml"
    src = app / "src" / "app"
    if not (app / "package.json").is_file():
        print(json.dumps({"error": f"no package.json in {app}", "exit": 20}))
        return 20
    if not sm.is_file():
        print(json.dumps({"error": f"no sitemap at {sm}", "exit": 20}))
        return 20
    if not src.is_dir():
        print(json.dumps({"error": f"no src/app in {app}", "exit": 20}))
        return 20

    raw = sm.read_text(encoding="utf-8", errors="replace")
    urls = LOC.findall(raw)
    host = urls[0].split("/")[2] if urls and "//" in urls[0] else app.name
    routes, dupes = [], []
    for u in urls:
        path = "/" + u.split("//", 1)[-1].split("/", 1)[-1] if "//" in u else u
        path = re.sub(r"/+$", "", path) or "/"
        if path in routes:
            dupes.append(path)
        routes.append(path)

    pages = {p for p in src.rglob("page.*") if p.suffix in {".tsx", ".ts", ".jsx", ".js", ".mdx"}}
    def route_of(p: Path) -> str:
        rel = p.parent.relative_to(src)
        parts = [x for x in rel.parts if not (x.startswith("(") and x.endswith(")"))]
        return "/" + "/".join(parts).rstrip("/") if parts else "/"
    have = {route_of(p) for p in pages}
    dynamic = {r for r in have if "[" in r}

    ignore = tuple("/" + x.strip().strip("/") for x in a.ignore.split(",") if x.strip())
    findings, unknown = [], []
    for r in routes:
        if r in have:
            continue
        if any(r.startswith(d.split("[")[0]) for d in dynamic):
            unknown.append(r)
            continue
        findings.append({"kind": "sitemap-route-without-page", "severity": "high", "file": "public/sitemap.xml",
                         "line": 1, "ref": r, "ctx": {"host": host}, "resolved": None})
    static_routes = {r for r in routes if r not in unknown}
    for h in sorted(have - dynamic - static_routes):
        if h.startswith(ignore):
            continue
        findings.append({"kind": "page-missing-from-sitemap", "severity": "medium", "file": "src/app",
                         "line": 1, "ref": h, "ctx": {"host": host}, "resolved": None})
    for d in sorted(set(dupes)):
        findings.append({"kind": "duplicate-sitemap-entry", "severity": "low", "file": "public/sitemap.xml",
                         "line": 1, "ref": d, "ctx": {"host": host}, "resolved": None})

    for f in findings:
        key = f"routes|{host}|{f['kind']}|{f.get('ref')}"
        f["fingerprint"] = hashlib.sha1(key.encode()).hexdigest()[:16]
    doc = {
        "loop": "routes", "target": str(app),
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "counts": {"host": host, "sitemap_routes": len(routes), "source_pages": len(pages),
                   "dynamic_routes_skipped": len(unknown), "findings": len(findings)},
        "findings": findings, "exit": 10 if findings else 0,
    }
    print(json.dumps(doc, indent=1))
    return 10 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
