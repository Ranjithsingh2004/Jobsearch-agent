"""Jooble: aggregator with a free API key (jooble.org/api/about).

Skips cleanly with a log line if JOOBLE_API_KEY is absent.
"""
import logging

from ..models import Job

from .base import parse_dt, request_json

log = logging.getLogger(__name__)

API = "https://jooble.org/api/{key}"


def fetch(cfg: dict, keys: object) -> list[Job]:
    if not keys.jooble_api_key:
        log.info("jooble: no API key configured, skipping (free at jooble.org/api/about)")
        return []

    url = API.format(key=keys.jooble_api_key)
    location = (cfg.get("locations") or [""])[0]
    jobs: list[Job] = []

    for term in cfg.get("search_terms", [])[:5]:
        data = request_json(
            "POST", url, json_body={"keywords": term, "location": location, "page": 1}
        )
        for item in data.get("jobs", []):
            jobs.append(
                Job(
                    source="jooble",
                    title=item.get("title", ""),
                    company=item.get("company", "") or "Unknown",
                    location=item.get("location", ""),
                    url=item.get("link", ""),
                    description=item.get("snippet", ""),
                    salary=item.get("salary", "") or "",
                    posted_at=parse_dt(item.get("updated")),
                )
            )
    return jobs
