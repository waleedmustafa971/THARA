"""Polite HTTP client with retries, per-host rate limiting and streaming downloads."""
from __future__ import annotations

import hashlib
import logging
import threading
import time
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

import httpx
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from thara.config import USER_AGENT, settings

log = logging.getLogger(__name__)
# httpx logs full request URLs (including query-string credentials) at INFO
logging.getLogger("httpx").setLevel(logging.WARNING)

SECRET_PARAMS = {"key", "api_key", "apikey", "token", "access_token", "email", "password", "secret",
                 # presigned object-store redirects (e.g. HDX → S3) carry short-lived signed credentials
                 "x-amz-security-token", "x-amz-signature", "x-amz-credential", "signature", "sig",
                 "awsaccesskeyid", "x-amz-access-key-id"}


def redact_url(url) -> str:
    """URL with credential-like query values replaced, safe for manifests, logs and error messages."""
    u = urlparse(str(url))
    if not u.query:
        return str(url)
    q = [(k, "REDACTED" if k.lower() in SECRET_PARAMS else v) for k, v in parse_qsl(u.query, keep_blank_values=True)]
    return urlunparse(u._replace(query=urlencode(q)))


def _raise_for_status(r: httpx.Response) -> None:
    if r.is_error:
        raise httpx.HTTPStatusError(f"HTTP {r.status_code} for {redact_url(r.url)}", request=r.request, response=r)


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
        _raise_for_status(r)
        return r.json()


@retry(**_RETRY)
def post_form_json(url: str, data: dict, headers: dict | None = None, timeout: float | None = None):
    """POST a form (e.g. an OAuth token request) and return JSON. The body is never logged, and error
    messages carry only the status code and the redacted URL, never the submitted credentials."""
    _throttle.wait(url)
    with client(headers, timeout) as c:
        r = c.post(url, data=data)
        if r.status_code in (429, 500, 502, 503, 504, 520, 521, 522, 524):
            raise RetryableHTTPError(f"{r.status_code} for {redact_url(url)}")
        _raise_for_status(r)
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
        _raise_for_status(r)
        with open(tmp, "wb") as f:
            for chunk in r.iter_bytes(1 << 16):
                f.write(chunk)
                sha.update(chunk)
                n += len(chunk)
        meta = {
            "final_url": redact_url(r.url),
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
