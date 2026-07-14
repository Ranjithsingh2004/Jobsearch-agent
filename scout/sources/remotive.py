"""Remotive: free public API, remote-first roles. No key needed."""
from ..models import Job

from .base import parse_dt, request_json

API = "https://remotive.com/api/remote-jobs"


def fetch(cfg: dict, keys: object) -> list[Job]:
    jobs: list[Job] = []
    for term in cfg.get("search_terms", [])[:8]:
        data = request_json("GET", API, params={"search": term, "limit": 50})
        for item in data.get("jobs", []):
            jobs.append(
                Job(
                    source="remotive",
                    title=item.get("title", ""),
                    company=item.get("company_name", "Unknown"),
                    location=item.get("candidate_required_location", "") or "Remote",
                    url=item.get("url", ""),
                    description=item.get("description", ""),
                    salary=item.get("salary", "") or "",
                    posted_at=parse_dt(item.get("publication_date")),
                    remote=True,
                )
            )
    return jobs
