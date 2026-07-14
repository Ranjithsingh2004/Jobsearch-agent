"""Shared HTTP plumbing for job sources.

Retries only on transient failures (connection errors, timeouts, 5xx).
Client errors (4xx) fail immediately so a bad API key surfaces in the logs
instead of burning retry time.
"""
import logging
from datetime import datetime, timezone
from typing import Any, Optional

import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

log = logging.getLogger(__name__)

USER_AGENT = "job-scout-agent/1.0 (personal daily job digest)"
TIMEOUT = 25


class TransientHTTPError(Exception):
    """5xx responses worth retrying."""


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=8),
    retry=retry_if_exception_type(
        (requests.ConnectionError, requests.Timeout, TransientHTTPError)
    ),
    reraise=True,
)
def request_json(
    method: str,
    url: str,
    params: Optional[dict] = None,
    json_body: Optional[dict] = None,
    headers: Optional[dict] = None,
) -> Any:
    merged = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        merged.update(headers)
    resp = requests.request(
        method, url, params=params, json=json_body, headers=merged, timeout=TIMEOUT
    )
    if resp.status_code >= 500:
        raise TransientHTTPError(f"{resp.status_code} from {url}")
    resp.raise_for_status()
    return resp.json()


def parse_dt(value: Any) -> Optional[datetime]:
    """Best-effort datetime parsing: ISO strings, epoch seconds, epoch millis."""
    if value in (None, "", 0):
        return None
    try:
        if isinstance(value, (int, float)):
            ts = float(value)
            if ts > 1e12:  # millis
                ts /= 1000.0
            return datetime.fromtimestamp(ts, tz=timezone.utc)
        text = str(value).strip().replace("Z", "+00:00")
        dt = datetime.fromisoformat(text)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (ValueError, OSError, OverflowError):
        return None
