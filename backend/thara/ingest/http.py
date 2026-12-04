"""Polite HTTP client with retries, per-host rate limiting and streaming downloads."""
from __future__ import annotations

import hashlib
import logging
import threading
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from thara.config import USER_AGENT, settings

log = logging.getLogger(__name__)


class RetryableHTTPError(Exception):
    pass


class _HostThrottle:
    def __init__(self, min_interval: float):
        self.min_interval = min_interval
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()

    def wait(self, url: str) -> None:
        host = urlparse(url).netloc
        with self._lock:
            now = time.monotonic()
            last = self._last.get(host, 0.0)
            delay = self.min_interval - (now - last)
            if delay > 0:
                time.sleep(delay)
            self._last[host] = time.monotonic()


_throttle = _HostThrottle(settings.min_request_interval)


def client(headers: dict | None = None, timeout: float | None = None) -> httpx.Client:
    h = {"User-Agent": USER_AGENT}
    if headers:
        h.update(headers)
    return httpx.Client(
        timeout=httpx.Timeout(timeout or settings.http_timeout, connect=30),
        follow_redirects=True,
        headers=h,
    )


_RETRY = dict(
    retry=retry_if_exception_type((httpx.TransportError, RetryableHTTPError)),
    stop=stop_after_attempt(4),
    wait=wait_exponential(multiplier=2, min=2, max=60),
    reraise=True,
)


@retry(**_RETRY)
def get_json(url: str, params: dict | None = None, headers: dict | None = None, timeout: float | None = None):
    _throttle.wait(url)
    with client(headers, timeout) as c:
        r = c.get(url, params=params)
        if r.status_code in (429, 500, 502, 503, 504, 520, 521, 522, 524):
            raise RetryableHTTPError(f"{r.status_code} for {url}")
        r.raise_for_status()
        return r.json()


@retry(**_RETRY)
def download(url: str, dest: Path, params: dict | None = None, headers: dict | None = None,
             timeout: float | None = None) -> dict:
    """Stream ``url`` to ``dest``. Returns integrity metadata (sha256, bytes, headers)."""
    _throttle.wait(url)
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    sha = hashlib.sha256()
    n = 0
    with client(headers, timeout) as c, c.stream("GET", url, params=params) as r:
        if r.status_code in (429, 500, 502, 503, 504, 520, 521, 522, 524):
            raise RetryableHTTPError(f"{r.status_code} for {url}")
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_bytes(1 << 16):
                f.write(chunk)
                sha.update(chunk)
                n += len(chunk)
        meta = {
            "final_url": str(r.url),
            "status_code": r.status_code,
            "content_type": r.headers.get("content-type"),
            "etag": r.headers.get("etag"),
            "last_modified": r.headers.get("last-modified"),
        }
    if n == 0:
        tmp.unlink(missing_ok=True)
        raise ValueError(f"Empty response body from {url}")
    tmp.replace(dest)
    meta.update(sha256=sha.hexdigest(), bytes=n)
    return meta
