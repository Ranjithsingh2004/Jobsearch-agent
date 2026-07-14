"""Data models for the job scout agent."""
import hashlib
import re
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field

_TRACKING_PARAMS = re.compile(r"[?&](utm_[a-z]+|ref|source|src|gh_src|lever-source)[^&]*", re.I)
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")


def strip_html(text: str) -> str:
    """Remove HTML tags and collapse whitespace."""
    if not text:
        return ""
    text = _TAG_RE.sub(" ", text)
    return _WS_RE.sub(" ", text).strip()


def normalize_url(url: str) -> str:
    """Strip tracking params so the same posting dedupes across days."""
    if not url:
        return ""
    url = _TRACKING_PARAMS.sub("", url)
    return url.rstrip("?&/").lower()


class Job(BaseModel):
    source: str
    title: str
    company: str = "Unknown"
    location: str = ""
    url: str
    description: str = ""
    salary: str = ""
    posted_at: Optional[datetime] = None
    remote: bool = False

    @property
    def key(self) -> str:
        """Stable dedup key: normalized URL hash, falling back to title+company."""
        basis = normalize_url(self.url) or f"{self.title}|{self.company}".lower()
        return hashlib.sha1(basis.encode("utf-8", errors="ignore")).hexdigest()[:16]

    @property
    def snippet(self) -> str:
        return strip_html(self.description)[:700]

    @property
    def age_days(self) -> float:
        if not self.posted_at:
            return 999.0
        now = datetime.now(timezone.utc)
        posted = self.posted_at if self.posted_at.tzinfo else self.posted_at.replace(tzinfo=timezone.utc)
        return max((now - posted).total_seconds() / 86400.0, 0.0)


class ScoredJob(BaseModel):
    job: Job
    score: int = Field(ge=0, le=100)
    reasons: str = ""
    matched_skills: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    pitch: str = ""
    scored_by: str = "llm"  # "llm" or "heuristic"
