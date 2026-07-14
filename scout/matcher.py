"""Matching pipeline.

Stage 1 (free): word-boundary keyword prefilter, capped by recency, so only
a few dozen candidates ever reach the LLM.
Stage 2 (LLM): batched scoring, ~8 jobs per call, which keeps a full daily
run at roughly 7-8 LLM calls total. That fits comfortably inside the
OpenRouter free tier (50 requests/day on :free models) with NVIDIA NIM as
automatic failover.
Stage 3 (LLM): short tailored pitches for the top matches, one call.

Every LLM step degrades to a keyword heuristic instead of crashing, so the
morning email always arrives.
"""
import json
import logging
import re
from typing import Optional

from langchain_core.messages import HumanMessage, SystemMessage

from .models import Job, ScoredJob

log = logging.getLogger(__name__)

SCORE_SYSTEM = (
    "You evaluate job postings for one specific early-career candidate. "
    "Be strict and honest; do not inflate scores. "
    "Output ONLY a valid JSON array. No markdown fences, no prose."
)

PITCH_SYSTEM = (
    "You write short application pitches for a specific candidate. "
    "First person, 2-3 sentences per job, concrete and specific to that job. "
    "Reference only the candidate's real projects and experience from the resume. "
    "Never use em dashes. Never use the words: passionate, excited, thrilled, "
    "leverage, synergy. Output ONLY a valid JSON array. No markdown, no prose."
)


def _patterns(keywords: list[str]) -> list[re.Pattern]:
    return [re.compile(rf"\b{re.escape(k.strip().lower())}\b") for k in keywords if k.strip()]


def prefilter(jobs: list[Job], cfg: dict) -> list[Job]:
    include = _patterns(cfg.get("include_keywords", []))
    exclude = _patterns(cfg.get("exclude_keywords", []))
    kept: list[Job] = []
    for job in jobs:
        title = job.title.lower()
        text = f"{title} {job.snippet.lower()}"
        if include and not any(p.search(text) for p in include):
            continue
        if any(p.search(title) for p in exclude):
            continue
        kept.append(job)
    kept.sort(key=lambda j: j.age_days)
    cap = int(cfg.get("max_jobs_to_llm", 48))
    if len(kept) > cap:
        log.info("prefilter: capping %d candidates to freshest %d", len(kept), cap)
    return kept[:cap]


def heuristic_score(job: Job, cfg: dict) -> ScoredJob:
    """Keyword-overlap fallback. Deliberately never awards 90+, so heuristic
    days are visually distinguishable from LLM-scored days in the digest."""
    include = cfg.get("include_keywords", [])
    title = job.title.lower()
    text = f"{title} {job.snippet.lower()}"
    title_pats = _patterns(include)
    title_hits = sum(1 for p in title_pats if p.search(title))
    body_hits = sum(1 for p in title_pats if p.search(text))
    score = 30 + title_hits * 12 + body_hits * 3
    if job.age_days <= 2:
        score += 5
    matched = [k for k, p in zip(include, title_pats) if p.search(text)][:6]
    return ScoredJob(
        job=job,
        score=max(0, min(score, 85)),
        reasons="Keyword-overlap estimate (LLM unavailable this run)",
        matched_skills=matched,
        scored_by="heuristic",
    )


def extract_json_array(text: str) -> list:
    """Tolerant JSON-array extraction: strips code fences, trims prose,
    repairs trailing commas. Free models are not always tidy."""
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("no JSON array found in model output")
    raw = text[start : end + 1]
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        repaired = re.sub(r",\s*([\]}])", r"\1", raw)
        return json.loads(repaired)


def _chunks(items: list, size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def llm_score(
    llm, resume: str, cfg: dict, jobs: list[Job], deadline_ts: float | None = None
) -> list[ScoredJob]:
    """deadline_ts: absolute time.time() after which remaining batches fall back
    to heuristic scoring. Keeps the run inside Vercel's 300s Hobby max duration."""
    import time as _time

    if llm is None:
        return [heuristic_score(j, cfg) for j in jobs]

    hint = cfg.get("profile", {}).get("experience_hint", "")
    locations = ", ".join(cfg.get("locations", []))
    batch_size = int(cfg.get("llm_batch_size", 8))
    scored: list[ScoredJob] = []

    for chunk in _chunks(jobs, batch_size):
        indexed = list(enumerate(chunk, start=1))
        if deadline_ts is not None and _time.time() > deadline_ts:
            log.warning("LLM deadline reached; heuristic scoring for remaining %d jobs", len(chunk))
            scored.extend(heuristic_score(j, cfg) for _, j in indexed)
            continue
        payload = json.dumps(
            [
                {
                    "id": i,
                    "title": j.title,
                    "company": j.company,
                    "location": j.location,
                    "snippet": j.snippet[:600],
                }
                for i, j in indexed
            ],
            ensure_ascii=False,
        )
        prompt = (
            f"CANDIDATE RESUME:\n{resume[:4000]}\n\n"
            f"TARGET PROFILE: {hint}\n"
            f"ACCEPTABLE LOCATIONS: {locations} or fully remote.\n\n"
            f"JOBS:\n{payload}\n\n"
            "For EVERY job id above, output exactly one object:\n"
            '{"id": <int>, "score": <int 0-100>, "reasons": "<max 22 words>", '
            '"matched_skills": [<max 6 strings>], "gaps": [<max 3 strings>]}\n\n'
            "Scoring rubric: 90-100 near-perfect junior agentic-AI / RAG / LLM "
            "engineering fit; 70-89 strong fit; 50-69 partial fit; below 50 "
            "off-target. Hard-penalize roles requiring 4+ years of experience, "
            "staff/principal/lead seniority, or non-engineering work.\n"
            "Return ONLY the JSON array."
        )
        try:
            resp = llm.invoke([SystemMessage(content=SCORE_SYSTEM), HumanMessage(content=prompt)])
            rows = extract_json_array(resp.content)
            by_id = {int(r["id"]): r for r in rows if isinstance(r, dict) and "id" in r}
            for i, job in indexed:
                row = by_id.get(i)
                if row is None:
                    scored.append(heuristic_score(job, cfg))
                    continue
                scored.append(
                    ScoredJob(
                        job=job,
                        score=max(0, min(int(row.get("score", 0)), 100)),
                        reasons=str(row.get("reasons", ""))[:220],
                        matched_skills=[str(s) for s in (row.get("matched_skills") or [])][:6],
                        gaps=[str(g) for g in (row.get("gaps") or [])][:3],
                        scored_by="llm",
                    )
                )
        except Exception as exc:
            log.warning("LLM scoring batch failed (%s); heuristic fallback for %d jobs", exc, len(chunk))
            scored.extend(heuristic_score(j, cfg) for _, j in indexed)
    return scored


def attach_pitches(llm, resume: str, cfg: dict, top: list[ScoredJob]) -> None:
    """Generate a paste-ready 2-3 sentence pitch for the top matches. One call."""
    if llm is None or not top:
        return
    n = int(cfg.get("pitch_top_n", 5))
    targets = top[:n]
    payload = json.dumps(
        [
            {"id": i, "title": s.job.title, "company": s.job.company, "snippet": s.job.snippet[:400]}
            for i, s in enumerate(targets, start=1)
        ],
        ensure_ascii=False,
    )
    prompt = (
        f"CANDIDATE RESUME:\n{resume[:4000]}\n\n"
        f"JOBS:\n{payload}\n\n"
        'For every job id, output {"id": <int>, "pitch": "<2-3 sentences>"}. '
        "The pitch is what the candidate would paste into an application form or "
        "a recruiter DM: name one specific, relevant thing they built and why it "
        "maps to this exact role. Return ONLY the JSON array."
    )
    try:
        resp = llm.invoke([SystemMessage(content=PITCH_SYSTEM), HumanMessage(content=prompt)])
        rows = extract_json_array(resp.content)
        by_id = {int(r["id"]): str(r.get("pitch", "")) for r in rows if isinstance(r, dict) and "id" in r}
        for i, s in enumerate(targets, start=1):
            s.pitch = by_id.get(i, "").strip()[:600]
    except Exception as exc:
        log.warning("Pitch generation failed (%s); digest ships without pitches", exc)
