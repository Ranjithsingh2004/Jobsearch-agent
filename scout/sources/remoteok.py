"""RemoteOK: free public JSON feed of latest remote roles. No key needed.

Their terms ask for attribution and a link back when republishing; this agent
only reads the feed for a personal digest and links every job to its original
RemoteOK URL, which satisfies that.
"""
from ..models import Job

from .base import parse_dt, request_json

API = "https://remoteok.com/api"


def fetch(cfg: dict, keys: object) -> list[Job]:
    data = request_json("GET", API)
    jobs: list[Job] = []
    if not isinstance(data, list):
        return jobs
    for item in data:
        if not isinstance(item, dict):
            continue
        title = item.get("position") or item.get("title")
        if not title:  # first element is a legal/metadata notice
            continue
        tags = " ".join(item.get("tags", []) or [])
        jobs.append(
            Job(
                source="remoteok",
                title=title,
                company=item.get("company", "Unknown"),
                location=item.get("location", "") or "Remote",
                url=item.get("url", ""),
                description=f"{item.get('description', '')} {tags}",
                salary=_salary(item),
                posted_at=parse_dt(item.get("date")),
                remote=True,
            )
        )
    return jobs


def _salary(item: dict) -> str:
    lo, hi = item.get("salary_min"), item.get("salary_max")
    if lo and hi:
        return f"${int(lo):,} - ${int(hi):,}"
    return ""
