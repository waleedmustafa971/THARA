"""Optional access control for the THARA API.

* ``THARA_API_KEY``: when set, every ``/api/v1/*`` route except ``/api/v1/health`` requires the key in
  an ``X-API-Key`` header or an ``Authorization: Bearer`` header. When unset (the default for local use),
  the API is open. The key is read from the environment on each request, compared in constant time and
  never logged or echoed.
* ``THARA_POST_RATE_LIMIT``: maximum POST requests (scenario simulation, optimisation) per client per
  60 s; default 20, ``0`` disables. These endpoints are CPU-heavy and write to the audit log.
* ``THARA_CORS_ORIGINS``: comma-separated allowed browser origins; default is local development origins
  only. The bundled frontend is same-origin (Vite or nginx proxy) and needs no CORS.

This is a single shared key, suitable for a trusted deployment behind TLS. It is not user management.
"""
from __future__ import annotations

import hmac
import os
import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

OPEN_PATHS = {"/api/v1/health"}
DEFAULT_CORS = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://localhost:8080"


def cors_origins() -> list[str]:
    return [o.strip() for o in os.getenv("THARA_CORS_ORIGINS", DEFAULT_CORS).split(",") if o.strip()]


def _presented_key(request: Request) -> str | None:
    k = request.headers.get("x-api-key")
    if k:
        return k
    auth = request.headers.get("authorization", "")
    return auth[7:].strip() if auth.lower().startswith("bearer ") else None


class AccessControl(BaseHTTPMiddleware):
    def __init__(self, app):
        super().__init__(app)
        self._hits: dict[str, deque] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/v1") and path not in OPEN_PATHS and request.method != "OPTIONS":
            expected = os.getenv("THARA_API_KEY")
            if expected:
                got = _presented_key(request)
                if not got or not hmac.compare_digest(got.encode(), expected.encode()):
                    return JSONResponse({"detail": "API key required (X-API-Key header)."}, status_code=401,
                                        headers={"WWW-Authenticate": "Bearer"})
            if request.method == "POST":
                limit = int(os.getenv("THARA_POST_RATE_LIMIT", "20"))
                if limit > 0:
                    client = request.client.host if request.client else "unknown"
                    now, q = time.monotonic(), self._hits[client]
                    while q and now - q[0] > 60:
                        q.popleft()
                    if len(q) >= limit:
                        retry = int(60 - (now - q[0])) + 1
                        return JSONResponse({"detail": f"Rate limit: {limit} POST requests per minute."},
                                            status_code=429, headers={"Retry-After": str(retry)})
                    q.append(now)
        return await call_next(request)
