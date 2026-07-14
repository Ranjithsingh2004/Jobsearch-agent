"""Lever: public postings API per company. Same idea as the Greenhouse
watchlist. Add tokens in config.yaml (the slug in jobs.lever.co/<token>).
"""
import logging

from ..models import Job

from .base import parse_dt, request_json

log = logging.getLogger(__name__)

API = "https://api.lever.co/v0/postings/{company}"


def fetch(cfg: dict, keys: object) -> list[Job]:
    jobs: list[Job] = []
    for token in cfg.get("lever_companies", []) or []:
        try:
            data = request_json("GET", API.format(company=token), params={"mode": "json"})
        except Exception as exc:
            log.warning("lever[%s] failed: %s", token, exc)
            continue
        if not isinstance(data, list):
            continue
        company = token.replace("-", " ").title()
        for item in data:
            cats = item.get("categories") or {}
            jobs.append(
                Job(
                    source="lever",
                    title=item.get("text", ""),
                    company=company,
                    location=cats.get("location", ""),
                    url=item.get("hostedUrl", ""),
                    description=item.get("descriptionPlain", ""),
                    posted_at=parse_dt(item.get("createdAt")),
                )
            )
    return jobs
