"""Scan HireDoor Bangalore listings and report the apply channel for each.

Prints a JSON array on stdout: title, company, location, url, emails, forms,
and whether the listing has a real employer email address.
"""
import json
import re
import sys
import time
import urllib.request

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
BASE = "https://hiredoor.in"
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
SLUG_RE = re.compile(r'href="(/jobs/[a-z0-9][a-z0-9-]*)"')


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def listing_slugs(pages=3):
    seen = []
    for p in range(1, pages + 1):
        try:
            html = get(f"{BASE}/jobs/bangalore?page={p}")
        except Exception as e:  # noqa: BLE001
            print(f"list page {p} failed: {e}", file=sys.stderr)
            break
        found = [m for m in SLUG_RE.findall(html)]
        new = [s for s in dict.fromkeys(found) if s not in seen]
        if not new:
            break
        seen.extend(new)
        time.sleep(0.4)
    return seen


def parse(slug, html):
    title = ""
    m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
    if m:
        title = re.sub(r"<[^>]+>", " ", m.group(1)).strip()

    company = ""
    m = re.search(r'"hiringOrganization"\s*:\s*\{[^}]*?"name"\s*:\s*"([^"]+)"', html, re.S)
    if m:
        company = m.group(1)
    if not company:
        m = re.search(r'"companyName"\s*:\s*"([^"]+)"', html)
        company = m.group(1) if m else ""

    loc = ""
    m = re.search(r'Location</[^>]+>\s*<[^>]+>([^<]{2,80})<', html, re.S)
    if m:
        loc = m.group(1).strip()
    if not loc:
        m = re.search(r'"jobLocation"[^}]*?"addressLocality"\s*:\s*"([^"]+)"', html, re.S)
        loc = m.group(1) if m else ""

    emails = sorted(
        e for e in set(EMAIL_RE.findall(html))
        if "hiredoor" not in e.lower() and not e.lower().endswith(".png")
    )
    forms = sorted(set(re.findall(r"https://docs\.google\.com/forms/[^\"'\\ ]+", html)))
    site = sorted(set(re.findall(r"https://(?:www\.)?([a-z0-9-]+\.(?:ai|com|in|io|co|tech|org))(?:/|\")", html)))
    return {
        "title": title,
        "company": company,
        "location": loc,
        "url": BASE + slug,
        "emails": emails,
        "forms": forms,
        "sites": [s for s in site if s not in {"hiredoor.in", "google.com", "schema.org", "razorpay.com", "gstatic.com", "googleapis.com", "whatsapp.com", "supabase.co"}],
    }


def main():
    slugs = listing_slugs()
    print(f"found {len(slugs)} listings", file=sys.stderr)
    out = []
    for i, slug in enumerate(slugs, 1):
        try:
            html = get(BASE + slug)
        except Exception as e:  # noqa: BLE001
            print(f"{slug} failed: {e}", file=sys.stderr)
            continue
        row = parse(slug, html)
        out.append(row)
        print(f"[{i}/{len(slugs)}] {row['title'][:45]!r} emails={len(row['emails'])}", file=sys.stderr)
        time.sleep(0.3)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
