"""Job Scout on Vercel. FastAPI app auto-detected from main.py.

Routes:
  GET  /               control-room UI
  GET  /api/bootstrap  {initialized, blob_enabled}    (public, booleans only)
  POST /api/login      {password}                     -> masked config + status
  POST /api/config     {password|new_password, config}-> merge + save
  POST /api/run        {password}                     -> run pipeline now
  POST /api/digest     {password}                     -> last digest HTML
  GET  /api/cron       Vercel Cron entry (CRON_SECRET if set, else 6h guard)

Secrets are write-only: no endpoint ever returns stored key values.
"""
import copy
import logging
import os
from datetime import datetime, timezone

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse

from scout.defaults import DEFAULT_CONFIG, SECRET_FIELDS, hash_password, verify_password
from scout.pipeline import run_pipeline
from scout.store import kv
from scout.webui import PAGE

logging.basicConfig(level=logging.INFO, format="%(levelname)-7s %(name)s: %(message)s")
log = logging.getLogger("job-scout")

app = FastAPI(title="Job Scout", docs_url=None, redoc_url=None)

MIN_CRON_INTERVAL_S = 6 * 3600


# ---------- helpers ----------

def load_config() -> dict | None:
    return kv.get_json("config")


def save_config(config: dict) -> None:
    kv.set_json("config", config)


def require_password(config: dict | None, password: str | None) -> dict:
    admin = (config or {}).get("admin") or {}
    if not admin.get("hash"):
        raise HTTPException(status_code=409, detail="Not initialized")
    if not verify_password(password or "", admin.get("salt", ""), admin.get("hash", "")):
        raise HTTPException(status_code=401, detail="Invalid password")
    return config


def masked_view(config: dict) -> dict:
    secrets = config.get("secrets", {})
    return {
        "ok": True,
        "secrets_set": {k: bool(secrets.get(k)) for k in SECRET_FIELDS},
        "search": config.get("search", {}),
        "profile": {
            "resume": config.get("profile", {}).get("resume", ""),
            "experience_hint": config.get("profile", {}).get("experience_hint", ""),
        },
        "models": config.get("models", {}),
        "last_run": kv.get_json("last_run") or {},
        "blob_enabled": kv.enabled,
        "blob_access": kv.access_mode,
    }


def deep_merge_config(config: dict, updates: dict) -> dict:
    """Merge UI updates. Secrets: only provided non-empty values overwrite;
    the literal string "__clear__" removes a stored secret."""
    for field, value in (updates.get("secrets") or {}).items():
        if field not in SECRET_FIELDS:
            continue
        value = (value or "").strip()
        if value == "__clear__":
            config["secrets"][field] = ""
        elif value:
            config["secrets"][field] = value
    for section in ("search", "models", "smtp"):
        for k, v in (updates.get(section) or {}).items():
            config.setdefault(section, {})[k] = v
    for k, v in (updates.get("profile") or {}).items():
        if k in ("resume", "experience_hint", "name") and isinstance(v, str):
            config.setdefault("profile", {})[k] = v
    return config


# ---------- routes ----------

@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return PAGE


@app.get("/api/bootstrap")
def bootstrap():
    config = load_config()
    return {
        "initialized": bool(config and (config.get("admin") or {}).get("hash")),
        "blob_enabled": kv.enabled,
    }


@app.post("/api/login")
def login(payload: dict = Body(...)):
    config = load_config()
    require_password(config, payload.get("password"))
    return masked_view(config)


@app.post("/api/config")
def update_config(payload: dict = Body(...)):
    config = load_config()
    initialized = bool(config and (config.get("admin") or {}).get("hash"))

    if not initialized:
        new_pw = (payload.get("new_password") or "").strip()
        if len(new_pw) < 8:
            raise HTTPException(status_code=400, detail="Password must be 8+ characters")
        config = copy.deepcopy(DEFAULT_CONFIG)
        salt, digest = hash_password(new_pw)
        config["admin"] = {"salt": salt, "hash": digest}
    else:
        require_password(config, payload.get("password"))

    config = deep_merge_config(config, payload.get("config") or {})
    save_config(config)
    return masked_view(config)


@app.post("/api/run")
def run_now(payload: dict = Body(...)):
    config = require_password(load_config(), payload.get("password"))
    started = datetime.now(timezone.utc).isoformat()
    kv.set_json("last_run", {"started_at": started, "status": "running", "trigger": "manual"})
    try:
        summary = run_pipeline(config, trigger="manual")
        kv.set_json("last_run", {"started_at": started, "status": "ok", **summary})
        return summary
    except Exception as exc:
        log.exception("manual run failed")
        kv.set_json("last_run", {"started_at": started, "status": "error", "error": str(exc)})
        raise HTTPException(status_code=500, detail=f"Run failed: {exc}")


@app.post("/api/digest")
def last_digest(payload: dict = Body(...)):
    require_password(load_config(), payload.get("password"))
    return kv.get_json("last_digest", {}) or {}


@app.get("/api/cron")
def cron(request: Request):
    cron_secret = os.environ.get("CRON_SECRET")
    authed = False
    if cron_secret:
        if request.headers.get("authorization") != f"Bearer {cron_secret}":
            raise HTTPException(status_code=401, detail="Bad cron auth")
        authed = True

    config = load_config()
    if not config or not (config.get("admin") or {}).get("hash"):
        return {"skipped": "not configured yet"}

    last = kv.get_json("last_run") or {}
    if not authed and last.get("started_at"):
        try:
            started = datetime.fromisoformat(last["started_at"])
            age = (datetime.now(timezone.utc) - started).total_seconds()
            if age < MIN_CRON_INTERVAL_S:
                return {"skipped": f"ran {int(age // 60)} min ago", "last": last.get("status")}
        except ValueError:
            pass

    started = datetime.now(timezone.utc).isoformat()
    kv.set_json("last_run", {"started_at": started, "status": "running", "trigger": "cron"})
    try:
        summary = run_pipeline(config, trigger="cron")
        kv.set_json("last_run", {"started_at": started, "status": "ok", **summary})
        return summary
    except Exception as exc:
        log.exception("cron run failed")
        kv.set_json("last_run", {"started_at": started, "status": "error", "error": str(exc)})
        return {"status": "error", "error": str(exc)}
