"""Greenhouse: public job-board API per company. Highest-signal source since
it is the company's own ATS, hours-fresh, zero key needed.

Add board tokens in config.yaml (the slug in boards.greenhouse.io/<token>).
"""
import html as html_lib
import logging

from ..models import Job

from .base import parse_dt, request_json

log = logging.getLogger(__name__)

API = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs"


def fetch(cfg: dict, keys: object) -> list[Job]:
    jobs: list[Job] = []
    for board in cfg.get("greenhouse_boards", []) or []:
        try:
            data = request_json("GET", API.format(board=board), params={"content": "true"})
        except Exception as exc:  # one dead board shouldn't kill the watchlist
            log.warning("greenhouse[%s] failed: %s", board, exc)
            continue
        company = board.replace("-", " ").title()
        for item in data.get("jobs", []):
            content = html_lib.unescape(item.get("content", "") or "")
            jobs.append(
                Job(
                    source="greenhouse",
                    title=item.get("title", ""),
                    company=company,
                    location=(item.get("location") or {}).get("name", ""),
                    url=item.get("absolute_url", ""),
                    description=content,
                    posted_at=parse_dt(item.get("updated_at")),
                )
            )
    return jobs
