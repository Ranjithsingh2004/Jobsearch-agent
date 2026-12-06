"""Decode Cloudflare-protected emails and collect Hasjob postings that accept applications by email."""
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"}
LISTINGS = [
    "https://hasjob.co/?l=Bangalore",
    "https://hasjob.co/",
    "https://hasjob.co/?l=Remote",
]


def cf_decode(hexstr):
    key = int(hexstr[:2], 16)
    out = "".join(chr(int(hexstr[i:i + 2], 16) ^ key) for i in range(2, len(hexstr), 2))
    return out


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def text_of(html):
    t = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", html, flags=re.S | re.I)
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&#39;", "'").replace("&quot;", '"')
    return re.sub(r"\s+", " ", t).strip()


def scan_post(url):
    try:
        html = fetch(url)
    except Exception:
        return None
    emails = set()
    for enc in re.findall(r"/cdn-cgi/l/email-protection#([0-9a-fA-F]+)", html):
        try:
            emails.add(cf_decode(enc).lower())
        except Exception:
            pass
    emails.update(e.lower() for e in re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", html))
    emails = {e for e in emails if "." in e.split("@")[-1] and not e.endswith((".png", ".jpg", ".gif", ".webp"))}
    if not emails:
        return None
    title = ""
    m = re.search(r"<title>(.*?)</title>", html, re.S)
    if m:
        title = re.sub(r"\s+", " ", text_of(m.group(1)))
    body = text_of(html)
    loc = ""
    for pat in [r"Location:?\s*([A-Za-z ,/+-]{2,40})", r"Job Location\s*([A-Za-z ,/+-]{2,40})"]:
        m = re.search(pat, body, re.I)
        if m:
            loc = m.group(1).strip()
            break
    return {"url": url, "title": title, "location": loc, "emails": sorted(emails)}


def main():
    urls = []
    for listing in LISTINGS:
        try:
            html = fetch(listing)
        except Exception as e:
            print(f"listing failed {listing}: {e}", file=sys.stderr)
            continue
        urls += re.findall(r'href="(/[a-z0-9.\-]+\.[a-z]{2,}/[a-z0-9]+)"', html)
    urls = sorted(set(urls))
    print(f"posts found: {len(urls)}", file=sys.stderr)
    with ThreadPoolExecutor(max_workers=10) as ex:
        results = [r for r in ex.map(scan_post, [f"https://hasjob.co{u}" for u in urls]) if r]
    print(json.dumps(results, indent=1))
    print(f"posts with email: {len(results)}", file=sys.stderr)


if __name__ == "__main__":
    main()
