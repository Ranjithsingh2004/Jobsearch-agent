"""Find published hiring email addresses on Bangalore company career pages.

The address must appear on the company's own site (careers/jobs/contact page)
so we never invent a recipient. Only hiring-type addresses are kept.
"""
import json
import re
import sys
import urllib.request
from urllib.parse import urljoin, urlparse

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126 Safari/537.36"
}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PREFERRED = re.compile(r"^(careers?|jobs?|hr|hiring|talent|recruit\w*|people|apply|join|work|founders?|team)@", re.I)
PATHS = ["/careers", "/career", "/jobs", "/join-us", "/join", "/work-with-us", "/contact", "/contact-us", "/about"]
BAD_DOMAIN = re.compile(r"(sentry|wixpress|gstatic|google|facebook|twitter|linkedin|cloudflare|jsdelivr|example|domain|schema)", re.I)


def fetch(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=8) as r:
        if "text/html" not in (r.headers.get("Content-Type") or ""):
            return ""
        return r.read().decode("utf-8", "replace")


def scan_domain(domain):
    hits, role_pages = [], []
    for p in PATHS:
        url = f"https://{domain}{p}"
        try:
            html = fetch(url)
        except Exception:
            continue
        if not html:
            continue
        for m in EMAIL_RE.findall(html):
            e = m.strip(".").lower()
            if not e.endswith("@" + domain.lower()) and domain.lower() not in e:
                continue
            if BAD_DOMAIN.search(e):
                continue
            if PREFERRED.match(e):
                hits.append((e, url))
        if re.search(r"open (roles|positions)|we'?re hiring|current openings|job openings", html, re.I):
            role_pages.append(url)
    return sorted(set(hits)), sorted(set(role_pages))


def main():
    from concurrent.futures import ThreadPoolExecutor

    domains_file = sys.argv[1] if len(sys.argv) > 1 else "tools/target_domains.json"
    domains = json.load(open(domains_file))
    skip = ("amazon.com", "apple.com", "airbus.com", "amd.com", "microsoft.com", "google.com")
    domains = [d for d in domains if not d.endswith(skip)]

    def work(d):
        try:
            emails, role_pages = scan_domain(d)
        except Exception:
            return {"domain": d, "emails": [], "sources": {}, "role_pages": []}
        return {"domain": d, "emails": [e for e, _ in emails],
                "sources": {e: u for e, u in emails}, "role_pages": role_pages}

    with ThreadPoolExecutor(max_workers=12) as ex:
        out = list(ex.map(work, domains))

    for r in out:
        if r["emails"]:
            print(f"{r['domain']}: {r['emails']}", file=sys.stderr)
    print(json.dumps([r for r in out if r["emails"]], indent=1))


if __name__ == "__main__":
    main()
