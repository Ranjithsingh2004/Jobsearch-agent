"""One-shot pipeline invoked by /api/cron and the Run Now button.

Serverless adaptations vs the GitHub Actions edition:
- sources fetch in parallel (ThreadPoolExecutor) to cut wall time
- LLM scoring carries an absolute deadline so the invocation always
  finishes inside Vercel's 300s Hobby max duration
- dedup state and the last digest live in Vercel Blob, not the filesystem
"""
import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from langchain_openai import ChatOpenAI

from .defaults import SECRET_FIELDS
from .emailer import render_html, render_text, send_email
from .matcher import attach_pitches, heuristic_score, llm_score, prefilter
from .sources import REGISTRY
from .store import kv

log = logging.getLogger(__name__)

PRUNE_DAYS = 60
LLM_DEADLINE_S = 210  # leave headroom for pitches + email inside 300s
OPENROUTER_BASE = "https://openrouter.ai/api/v1"
NVIDIA_NIM_BASE = "https://integrate.api.nvidia.com/v1"


def build_llm(secrets: dict, models: dict):
    providers = []
    if secrets.get("openrouter_api_key"):
        providers.append(
            ChatOpenAI(
                model=models.get("openrouter_model", "meta-llama/llama-3.3-70b-instruct:free"),
                api_key=secrets["openrouter_api_key"],
                base_url=OPENROUTER_BASE,
                temperature=0.2,
                timeout=60,
                max_retries=1,
                default_headers={
                    "HTTP-Referer": "https://github.com/job-scout-agent",
                    "X-Title": "job-scout-agent",
                },
            )
        )
    if secrets.get("nvidia_api_key"):
        providers.append(
            ChatOpenAI(
                model=models.get("nvidia_model", "meta/llama-3.3-70b-instruct"),
                api_key=secrets["nvidia_api_key"],
                base_url=NVIDIA_NIM_BASE,
                temperature=0.2,
                timeout=60,
                max_retries=1,
            )
        )
    if not providers:
        return None
    return providers[0].with_fallbacks(providers[1:]) if len(providers) > 1 else providers[0]


def fetch_all_parallel(cfg: dict, keys) -> tuple[list, dict]:
    enabled = cfg.get("sources", {})
    jobs, stats = [], {}
    tasks = {name: fn for name, fn in REGISTRY.items() if enabled.get(name, True)}
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = {pool.submit(fn, cfg, keys): name for name, fn in tasks.items()}
        for fut in as_completed(futures):
            name = futures[fut]
            try:
                found = fut.result()
                stats[name] = len(found)
                jobs.extend(found)
                log.info("source %-11s -> %d jobs", name, len(found))
            except Exception as exc:
                stats[name] = -1
                log.warning("source %-11s FAILED: %s", name, exc)
    return jobs, stats


def run_pipeline(config: dict, trigger: str) -> dict:
    t0 = time.time()
    now = datetime.now(timezone.utc)
    secrets = config.get("secrets", {})
    search = dict(config.get("search", {}))
    cfg = {**search, "profile": config.get("profile", {})}
    resume = config.get("profile", {}).get("resume", "")
    errors: list[str] = []

    keys = SimpleNamespace(
        adzuna_app_id=secrets.get("adzuna_app_id") or None,
        adzuna_app_key=secrets.get("adzuna_app_key") or None,
        jooble_api_key=secrets.get("jooble_api_key") or None,
    )

    # 1. Fetch + dedupe
    raw, stats = fetch_all_parallel(cfg, keys)
    unique = {}
    for job in raw:
        unique.setdefault(job.key, job)
    seen: dict[str, str] = kv.get_json("seen_jobs", {}) or {}
    new_jobs = [j for j in unique.values() if j.key not in seen]
    log.info("fetched=%d unique=%d new=%d", len(raw), len(unique), len(new_jobs))

    # 2. Score with a hard wall-clock deadline
    candidates = prefilter(new_jobs, cfg)
    llm = build_llm(secrets, config.get("models", {}))
    if llm:
        scored = llm_score(llm, resume, cfg, candidates, deadline_ts=t0 + LLM_DEADLINE_S)
    else:
        scored = [heuristic_score(j, cfg) for j in candidates]
        if candidates:
            errors.append("No LLM key configured; used keyword scoring")
    scored.sort(key=lambda s: (-s.score, s.job.age_days))

    min_score = int(cfg.get("min_score", 65))
    top = [s for s in scored if s.score >= min_score][: int(cfg.get("top_n", 10))]
    maybe = [s for s in scored if 50 <= s.score < min_score][: int(cfg.get("maybe_n", 8))]
    if llm and top and time.time() - t0 < LLM_DEADLINE_S + 30:
        attach_pitches(llm, resume, cfg, top)

    # 3. Render + deliver
    ist_date = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%d %b")
    subject = f"Job Scout: {len(top)} strong matches - {ist_date}"
    html_body = render_html(top, maybe, stats, scanned_new=len(new_jobs))
    text_body = render_text(top, maybe, scanned_new=len(new_jobs))
    kv.set_json("last_digest", {"html": html_body, "subject": subject,
                                "at": now.isoformat()})

    smtp_cfg = config.get("smtp", {})
    mailer = SimpleNamespace(
        smtp_host=smtp_cfg.get("host", "smtp.gmail.com"),
        smtp_port=int(smtp_cfg.get("port", 465)),
        smtp_user=secrets.get("smtp_user") or None,
        smtp_password=secrets.get("smtp_password") or None,
        email_from=secrets.get("smtp_user") or None,
        email_to=secrets.get("email_to") or None,
    )
    can_email = bool(mailer.smtp_user and mailer.smtp_password and mailer.email_to)
    should_send = bool(top or maybe) or bool(search.get("send_empty_digest", True))

    email_sent = False
    if should_send and can_email:
        try:
            send_email(mailer, subject, html_body, text_body)
            email_sent = True
        except Exception as exc:
            errors.append(f"Email failed: {exc}")
            log.warning("email send failed: %s", exc)
    elif should_send:
        errors.append("SMTP not configured; digest not emailed")

    # 4. Persist dedup state only when delivery succeeded (or nothing to deliver),
    #    so failed sends retry the same jobs on the next run.
    if email_sent or not should_send:
        cutoff = now - timedelta(days=PRUNE_DAYS)
        seen = {
            k: v for k, v in seen.items()
            if _parse_iso(v) > cutoff
        }
        for job in new_jobs:
            seen[job.key] = now.isoformat()
        kv.set_json("seen_jobs", seen)

    return {
        "trigger": trigger,
        "fetched": len(raw),
        "unique": len(unique),
        "new": len(new_jobs),
        "candidates": len(candidates),
        "top": len(top),
        "maybe": len(maybe),
        "llm_used": bool(llm),
        "email_sent": email_sent,
        "subject": subject,
        "duration_s": round(time.time() - t0, 1),
        "source_stats": stats,
        "errors": errors,
    }


def _parse_iso(value: str) -> datetime:
    try:
        dt = datetime.fromisoformat(value)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except (ValueError, TypeError):
        return datetime.now(timezone.utc)
