"""Scan NextRaise job detail pages for Bangalore roles that publish an email."""
import json
import re
import sys
import time
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
DETAIL = re.compile(r'href="(/jobs/[a-z0-9][a-z0-9-]*-[0-9a-f]{8,})"')


def fetch(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(8 * (i + 1))
                continue
            return ""
        except Exception:
            time.sleep(2)
    return ""


def text_of(html):
    t = re.sub(r"<(script|style).*?</\1>", " ", html, flags=re.S)
    t = re.sub(r"<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t)


def main():
    seeds = [
        "https://nextraise.ai/browse-jobs",
        "https://nextraise.ai/browse-jobs?page=2",
        "https://nextraise.ai/browse-jobs?page=3",
        "https://nextraise.ai/jobs/ai-engineer-jobs-in-india",
        "https://nextraise.ai/jobs/backend-engineer-jobs-in-india",
    ]
    links = []
    for s in seeds:
        html = fetch(s)
        for l in DETAIL.findall(html):
            if l not in links:
                links.append(l)
        time.sleep(3)
    print(f"{len(links)} detail links", file=sys.stderr)

    out = []
    for i, l in enumerate(links, 1):
        html = fetch("https://nextraise.ai" + l)
        if not html:
            continue
        t = text_of(html)
        if "angalore" not in t and "engaluru" not in t:
            continue
        mails = sorted({e.lower() for e in EMAIL_RE.findall(html)
                        if "nextraise" not in e.lower() and "example" not in e.lower()})
        if not mails:
            continue
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        title = re.sub(r"<[^>]+>", " ", h1.group(1)).strip() if h1 else ""
        company = ""
        m = re.search(r"\*\*([^*]{2,60})\*\*\s*·", t) or re.search(r"([A-Z][\w&.\- ]{2,40}) · Posted", t)
        if m:
            company = m.group(1).strip()
        out.append({"title": title, "company": company, "emails": mails, "url": "https://nextraise.ai" + l})
        print(f"[{i}/{len(links)}] {title[:50]} -> {mails}", file=sys.stderr)
        time.sleep(1.5)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
