"""Wider HireDoor Bangalore sweep: category hubs + extra pages, merged with the
first scan, reporting every listing that exposes a real employer email."""
import json
import re
import sys
import time
import urllib.request

sys.path.insert(0, "tools")
from hd_scan import BASE, parse, get  # noqa: E402

SEEDS = [
    "https://hiredoor.in/jobs/bangalore",
    "https://hiredoor.in/jobs/bangalore?page=2",
    "https://hiredoor.in/jobs/bangalore?page=3",
    "https://hiredoor.in/jobs?location=Bengaluru",
    "https://hiredoor.in/jobs?location=Bangalore&experience=0-1",
    "https://hiredoor.in/jobs?location=Bangalore&experience=1-3",
    "https://hiredoor.in/jobs/bangalore/software-engineer",
    "https://hiredoor.in/jobs/bangalore/backend-developer",
    "https://hiredoor.in/jobs/bangalore/full-stack-developer",
    "https://hiredoor.in/jobs/bangalore/machine-learning-engineer",
    "https://hiredoor.in/jobs/bangalore/frontend-developer",
    "https://hiredoor.in/jobs/bangalore/software-developer-intern",
    "https://hiredoor.in/jobs/bangalore/full-stack-developer-intern",
    "https://hiredoor.in/jobs/bangalore/qa-engineer",
    "https://hiredoor.in/jobs/0-1-years",
    "https://hiredoor.in/jobs/1-3-years",
]

SLUG_RE = re.compile(r'href="(/jobs/[a-z0-9][a-z0-9-]*)"')


def main():
    slugs = []
    for url in SEEDS:
        try:
            html = get(url)
        except Exception as e:  # noqa: BLE001
            print(f"seed failed {url}: {e}", file=sys.stderr)
            continue
        for s in SLUG_RE.findall(html):
            if s.count("-") >= 1 and s.rstrip("/").split("/")[-1].count("-") >= 1:
                if s not in slugs:
                    slugs.append(s)
        time.sleep(0.3)
    print(f"{len(slugs)} candidate slugs", file=sys.stderr)

    rows = []
    for i, slug in enumerate(slugs, 1):
        try:
            html = get(BASE + slug)
        except Exception as e:  # noqa: BLE001
            continue
        row = parse(slug, html)
        rows.append(row)
        if i % 25 == 0:
            print(f"{i}/{len(slugs)}", file=sys.stderr)
        time.sleep(0.25)

    keep = [
        r for r in rows
        if r["emails"] and r["company"]
        and ("angalore" in r["location"] or "angalore" in r["title"] or True)
    ]
    print(json.dumps(keep, indent=1))


if __name__ == "__main__":
    main()
