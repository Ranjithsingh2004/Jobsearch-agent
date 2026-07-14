"""API smoke tests. Run with: pytest -q
Uses the in-memory Blob fallback (no BLOB_READ_WRITE_TOKEN set), so no
network state is touched; job sources will fail gracefully offline."""
from fastapi.testclient import TestClient

import main
from scout.store import kv

client = TestClient(main.app)
PW = "correct-horse-battery"


def setup_module():
    kv._mem.clear()


def test_ui_and_bootstrap():
    assert "Control Room" in client.get("/").text
    assert client.get("/api/bootstrap").json()["initialized"] is False


def test_first_time_setup_and_auth():
    r = client.post("/api/config", json={"new_password": PW, "config": {}})
    assert r.status_code == 200
    assert r.json()["secrets_set"]["openrouter_api_key"] is False

    assert client.post("/api/login", json={"password": "wrong"}).status_code == 401
    assert client.post("/api/login", json={"password": PW}).status_code == 200


def test_secret_merge_is_write_only():
    r = client.post("/api/config", json={
        "password": PW,
        "config": {"secrets": {"openrouter_api_key": "sk-test-123",
                               "smtp_user": "a@b.com"},
                   "search": {"min_score": 70}},
    })
    body = r.json()
    assert body["secrets_set"]["openrouter_api_key"] is True
    assert body["search"]["min_score"] == 70
    assert "sk-test-123" not in r.text  # never echoed back

    # blank value keeps the stored secret; __clear__ removes it
    r = client.post("/api/config", json={
        "password": PW, "config": {"secrets": {"openrouter_api_key": ""}}})
    assert r.json()["secrets_set"]["openrouter_api_key"] is True
    r = client.post("/api/config", json={
        "password": PW, "config": {"secrets": {"openrouter_api_key": "__clear__"}}})
    assert r.json()["secrets_set"]["openrouter_api_key"] is False


def test_run_now_survives_offline_sources_and_missing_smtp():
    r = client.post("/api/run", json={"password": PW})
    assert r.status_code == 200
    body = r.json()
    assert body["email_sent"] is False
    assert any("SMTP" in e for e in body["errors"])
    assert client.post("/api/digest", json={"password": PW}).json().get("html")


def test_cron_interval_guard():
    r = client.get("/api/cron")
    assert r.status_code == 200
    assert "skipped" in r.json()  # manual run just happened
