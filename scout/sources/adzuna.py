"""Adzuna: free developer tier, strongest India coverage of the free sources.

Needs ADZUNA_APP_ID and ADZUNA_APP_KEY (free at developer.adzuna.com).
Skips cleanly with a log line if keys are absent.
"""
import logging

from ..models import Job

from .base import parse_dt, request_json

log = logging.getLogger(__name__)

API = "https://api.adzuna.com/v1/api/jobs/{country}/search/1"


def fetch(cfg: dict, keys: object) -> list[Job]:
    if not (keys.adzuna_app_id and keys.adzuna_app_key):
        log.info("adzuna: no API keys configured, skipping (free at developer.adzuna.com)")
        return []

    country = cfg.get("adzuna_country", "in")
    url = API.format(country=country)
    jobs: list[Job] = []

    for term in cfg.get("search_terms", [])[:6]:
        data = request_json(
            "GET",
            url,
            params={
                "app_id": keys.adzuna_app_id,
                "app_key": keys.adzuna_app_key,
                "what": term,
                "results_per_page": 50,
                "max_days_old": 3,
                "sort_by": "date",
                "content-type": "application/json",
            },
        )
        for item in data.get("results", []):
            jobs.append(
                Job(
                    source="adzuna",
                    title=item.get("title", ""),
                    company=(item.get("company") or {}).get("display_name", "Unknown"),
                    location=(item.get("location") or {}).get("display_name", ""),
                    url=item.get("redirect_url", ""),
                    description=item.get("description", ""),
                    salary=_salary(item),
                    posted_at=parse_dt(item.get("created")),
                )
            )
    return jobs


def _salary(item: dict) -> str:
    lo, hi = item.get("salary_min"), item.get("salary_max")
    if lo and hi:
        return f"{int(lo):,} - {int(hi):,}"
    return ""
