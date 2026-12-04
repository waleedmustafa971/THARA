"""Pipeline scheduling: single-instance lock, fixed daily run time, retry with backoff, status file.

    python -m thara.pipeline.run schedule            # long-running service (Docker `scheduler`)
    python -m thara.pipeline.run all                 # one run; safe to call from cron / systemd / Task Scheduler

Settings (environment):
    THARA_SCHEDULE_AT        daily run time, UTC "HH:MM" (default 03:30)
    THARA_RETRY_BASE_MIN     first retry delay after a failed run, minutes (default 15; doubles, max 6 h)
    THARA_LOCK_STALE_HOURS   a lock older than this is considered abandoned (default 6)

The lock (data/pipeline.lock) is taken by EVERY writing run, scheduled or manual, so two runs can never
write to the DuckDB file at the same time. The status file (data/pipeline_status.json) records the last
attempt, last success, consecutive failures, the next planned run and a short error class (never a
traceback with URLs or credentials). /api/v1/health reports it.
"""
from __future__ import annotations

import json
import logging
import os
import signal
import socket
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from thara.config import settings

log = logging.getLogger("thara.scheduler")
MAX_BACKOFF_MIN = 360


class PipelineLocked(RuntimeError):
    pass


def lock_path() -> Path:
    return settings.data_dir / "pipeline.lock"


def status_path() -> Path:
    return settings.data_dir / "pipeline_status.json"


def _now() -> datetime:
    return datetime.now(timezone.utc)


@contextmanager
def pipeline_lock(stale_hours: float | None = None):
    """Exclusive, cross-process lock via atomic file creation. A lock older than `stale_hours` (a crashed
    run) is broken and the event logged; a fresh lock raises PipelineLocked."""
    stale_hours = float(os.getenv("THARA_LOCK_STALE_HOURS", "6")) if stale_hours is None else stale_hours
    p = lock_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    for attempt in (1, 2):
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            try:
                info = json.loads(p.read_text(encoding="utf-8"))
                age_h = (_now() - datetime.fromisoformat(info["acquired_at"])).total_seconds() / 3600
            except (OSError, ValueError, KeyError):
                info, age_h = {}, float("inf")
            if attempt == 1 and age_h > stale_hours:
                log.warning("breaking stale pipeline lock (%.1f h old, holder %s)", age_h, info.get("holder"))
                p.unlink(missing_ok=True)
                continue
            raise PipelineLocked(f"another pipeline run holds the lock since {info.get('acquired_at')}") from None
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"holder": f"{socket.gethostname()}:{os.getpid()}", "acquired_at": _now().isoformat()}, f)
    try:
        yield
    finally:
        p.unlink(missing_ok=True)


def read_status() -> dict:
    try:
        return json.loads(status_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def write_status(**kw) -> dict:
    st = read_status() | kw
    p = status_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, indent=2, default=str), encoding="utf-8")
    tmp.replace(p)
    return st


def next_daily_run(at: str, now: datetime | None = None) -> datetime:
    now = now or _now()
    hh, mm = (int(x) for x in at.split(":"))
    t = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    return t if t > now else t + timedelta(days=1)


def backoff_minutes(failures: int, base: float | None = None) -> float:
    base = float(os.getenv("THARA_RETRY_BASE_MIN", "15")) if base is None else base
    return min(MAX_BACKOFF_MIN, base * 2 ** max(0, failures - 1))


def run_once(job) -> dict:
    """Run `job` under the lock and record the outcome in the status file."""
    write_status(last_attempt=_now().isoformat(), state="running")
    try:
        with pipeline_lock():
            res = job()
    except PipelineLocked as e:
        write_status(state="skipped_locked", last_skip_reason=str(e))
        raise
    except Exception as e:
        st = read_status()
        write_status(state="failed", last_error=type(e).__name__, last_failure=_now().isoformat(),
                     consecutive_failures=int(st.get("consecutive_failures", 0)) + 1)
        raise
    write_status(state="ok", last_success=_now().isoformat(), consecutive_failures=0, last_error=None,
                 last_run_id=res.get("run_id") if isinstance(res, dict) else None)
    return res


def serve(job, at: str | None = None) -> None:  # pragma: no cover - long-running loop
    at = at or os.getenv("THARA_SCHEDULE_AT", "03:30")
    stop = threading.Event()
    for sig in (signal.SIGTERM, signal.SIGINT):
        try:
            signal.signal(sig, lambda *_: stop.set())
        except (ValueError, OSError):
            pass
    log.info("scheduler started; daily run at %s UTC", at)
    while not stop.is_set():
        st = read_status()
        fails = int(st.get("consecutive_failures", 0))
        nxt = _now() + timedelta(minutes=backoff_minutes(fails)) if st.get("state") == "failed" and fails \
            else next_daily_run(at)
        write_status(next_run=nxt.isoformat(), scheduler="running")
        log.info("next pipeline run %s", nxt.isoformat())
        if stop.wait(max(0.0, (nxt - _now()).total_seconds())):
            break
        try:
            run_once(job)
        except PipelineLocked as e:
            log.warning("skipped: %s", e)
        except Exception:
            log.exception("scheduled pipeline run failed")
    write_status(scheduler="stopped")
    log.info("scheduler stopped")
