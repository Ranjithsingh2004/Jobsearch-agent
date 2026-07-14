"""Arbeitnow: free public job-board API. No key needed."""
from ..models import Job

from .base import parse_dt, request_json

API = "https://www.arbeitnow.com/api/job-board-api"


def fetch(cfg: dict, keys: object) -> list[Job]:
    jobs: list[Job] = []
    for page in (1, 2):
        data = request_json("GET", API, params={"page": page})
        for item in data.get("data", []):
            tags = " ".join(item.get("tags", []) or [])
            jobs.append(
                Job(
                    source="arbeitnow",
                    title=item.get("title", ""),
                    company=item.get("company_name", "Unknown"),
                    location=item.get("location", ""),
                    url=item.get("url", ""),
                    description=f"{item.get('description', '')} {tags}",
                    posted_at=parse_dt(item.get("created_at")),
                    remote=bool(item.get("remote")),
                )
            )
    return jobs
