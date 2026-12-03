"""Scan JobFound's sitemap for Bangalore postings that name an application email."""
import json
import re
import sys
import time
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
KEY = re.compile(r"(ai|ml|machine-learning|python|software|full-stack|backend|data|intern|fresher|engineer)", re.I)
CITY = re.compile(r"bangalore|bengaluru", re.I)
MONTH = re.compile(r"(december-2026|november-2026|october-2026)", re.I)
LIMIT = 400


def get(url, timeout=25):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def main():
    sm = get("https://jobfound.org/sitemap.xml", timeout=60)
    urls = re.findall(r"<loc>(https://jobfound\.org/job/[^<]+)</loc>", sm)
    print(f"sitemap jobs: {len(urls)}", file=sys.stderr)

    picked = []
    for u in urls:
        slug = u.rsplit("/", 1)[-1]
        if not CITY.search(slug) or not KEY.search(slug) or not MONTH.search(slug):
            continue
        picked.append(u)
    import os
    off = int(os.environ.get("SKIP", "0"))
    picked = picked[off:off + LIMIT]
    print(f"candidates: {len(picked)}", file=sys.stderr)

    out = []
    for i, u in enumerate(picked, 1):
        try:
            html = get(u)
        except Exception:
            continue
        mails = sorted({m.lower() for m in EMAIL_RE.findall(html)
                        if "jobfound" not in m.lower() and "example" not in m.lower()})
        if not mails:
            continue
        title = re.sub(r"<[^>]+>", " ", (re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S) or [None, ""])[1]).strip()
        t = re.sub(r"<(script|style).*?</\1>", " ", html, flags=re.S)
        t = re.sub(r"<[^>]+>", " ", t)
        t = re.sub(r"\s+", " ", t)
        ctx = ""
        for m in re.finditer(r"(send[^.]{0,90}" + re.escape(mails[0]) + r"|" + re.escape(mails[0]) + r"[^.]{0,60})", t, re.I):
            ctx = m.group(0)[:150]
            break
        out.append({"title": title, "emails": mails, "context": ctx, "url": u})
        print(f"[{i}/{len(picked)}] {title[:45]} -> {mails}", file=sys.stderr)
        time.sleep(0.3)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
