"""Blob-backed JSON key-value store.

All persistent state (config + secrets, seen-jobs set, last-run record) lives
in a Vercel Blob store under the jobscout/ prefix. Reads use use_cache=False
so config saves are visible to the very next request.

Recommended store type is PRIVATE (secrets are not reachable by URL). If the
store was created as public, the wrapper detects the access mode on first use
and keeps working; the UI surfaces a warning so it can be recreated properly.

With no BLOB_READ_WRITE_TOKEN present (local dev / tests) it degrades to an
in-process dict.
"""
import json
import logging
import os
import threading

log = logging.getLogger(__name__)

PREFIX = "jobscout/"


class BlobKV:
    def __init__(self):
        self._client = None
        self._access = os.environ.get("BLOB_ACCESS", "private")
        self._mem: dict[str, bytes] = {}
        self._lock = threading.Lock()

    @property
    def enabled(self) -> bool:
        return bool(os.environ.get("BLOB_READ_WRITE_TOKEN"))

    @property
    def access_mode(self) -> str:
        return self._access

    def _cli(self):
        if self._client is None:
            from vercel.blob import BlobClient

            self._client = BlobClient()
        return self._client

    def get_json(self, key: str, default=None):
        path = PREFIX + key
        if not self.enabled:
            raw = self._mem.get(path)
            return json.loads(raw.decode("utf-8")) if raw is not None else default
        for access in (self._access, _other(self._access)):
            try:
                res = self._cli().get(path, access=access, use_cache=False)
                with self._lock:
                    self._access = access
                return json.loads(res.content.decode("utf-8"))
            except Exception as exc:
                last = exc
        log.info("blob get %s -> missing (%s)", key, last)
        return default

    def set_json(self, key: str, value) -> None:
        path = PREFIX + key
        data = json.dumps(value, ensure_ascii=False).encode("utf-8")
        if not self.enabled:
            self._mem[path] = data
            return
        for access in (self._access, _other(self._access)):
            try:
                self._cli().put(
                    path, data, access=access, overwrite=True,
                    content_type="application/json",
                )
                with self._lock:
                    self._access = access
                return
            except Exception as exc:
                last = exc
        raise RuntimeError(f"blob put failed for {key}: {last}")


def _other(access: str) -> str:
    return "public" if access == "private" else "private"


kv = BlobKV()
