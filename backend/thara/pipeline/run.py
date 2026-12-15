"""End-to-end pipeline orchestrator and CLI.

    python -m thara.pipeline.run all            # ingest → normalise → geo → features → models → quality
    python -m thara.pipeline.run ingest [--force]
    python -m thara.pipeline.run check          # source availability report
    python -m thara.pipeline.run models [--force-retrain]
    python -m thara.pipeline.run schedule       # long-running scheduler: daily at THARA_SCHEDULE_AT (UTC),
                                                # retry with backoff, single-instance lock, status file

Retraining policy (models are NOT retrained on every run): retrain only when
  (a) a new IPC analysis round entered the panel, or
  (b) input datasets changed and the last training is older than RETRAIN_MIN_DAYS, or
  (c) --force-retrain is given.
Forecasts are regenerated whenever features change.
"""
from __future__ import annotations

import argparse
import json
import logging
import time
import uuid

from thara.storage import db, raw

log = logging.getLogger("thara.pipeline")
RETRAIN_MIN_DAYS = 30


def _state() -> dict:
    with db.session(read_only=True) as con:
        try:
            r = con.execute("SELECT detail FROM audit_log WHERE action='pipeline_state' ORDER BY ts DESC LIMIT 1").fetchone()
        except Exception:
            return {}
    return json.loads(r[0]) if r else {}


def _save_state(st: dict) -> None:
    with db.session() as con:
        con.execute("INSERT INTO audit_log VALUES (?,?,?,?,?)", [raw.utc_now_iso(), "pipeline", "pipeline_state",
                                                                "state", json.dumps(st)])


def retraining_decision(force: bool = False) -> tuple[bool, str]:
    import pandas as pd
    st = _state()
    with db.session(read_only=True) as con:
        rounds = sorted(con.execute("SELECT DISTINCT round FROM model_panel").df()["round"].tolist())
        snaps = {r[0]: r[1] for r in con.execute("SELECT dataset_id, last_snapshot FROM datasets").fetchall()}
    if force:
        return True, "forced"
    if not st.get("trained_at"):
        return True, "no previous training"
    if rounds != st.get("rounds"):
        return True, f"new IPC round(s): {sorted(set(rounds) - set(st.get('rounds', [])))}"
    age = (pd.Timestamp.now(tz="UTC") - pd.Timestamp(st["trained_at"])).days
    if snaps != st.get("snapshots") and age >= RETRAIN_MIN_DAYS:
        return True, f"inputs changed and last training {age} days old"
    return False, f"no new IPC round; last training {age} days ago"


def run_models(force_retrain: bool = False) -> dict:
    import pandas as pd

    from thara.models import analytics, bayes, food_security, prices
    retrain, why = retraining_decision(force_retrain)
    log.info("retraining decision: %s (%s)", retrain, why)
    with db.session(read_only=True) as con:
        panel = con.execute("SELECT * FROM model_panel").df()
        fc = con.execute("SELECT * FROM forecast_frame").df()
        monthly = con.execute("SELECT * FROM features_adm2_monthly").df()
        snaps = {r[0]: r[1] for r in con.execute("SELECT dataset_id, last_snapshot FROM datasets").fetchall()}
    out = {"retrain": retrain, "reason": why}
    if retrain:
        out["model_a"] = {k: v for k, v in food_security.run(panel, fc).items() if k != "summary"}
        out["model_b"] = {k: v for k, v in bayes.run(panel, fc).items() if k != "model"}
        out["model_e"] = list(prices.run())
        _save_state({"trained_at": raw.utc_now_iso(), "rounds": sorted(panel["round"].unique().tolist()),
                     "snapshots": snaps})
    analytics.model_c_spatial(panel)
    analytics.model_d_environment(panel, monthly)
    analytics.model_f_displacement(monthly, panel)
    analytics.model_i_access_watch(monthly, panel)
    return out


def run_all(force_ingest: bool = False, force_retrain: bool = False) -> dict:
    from thara.features.build import run_features
    from thara.geo.build import build_geography
    from thara.normalize.datasets import run_normalization
    from thara.pipeline.ingest import run_ingestion
    from thara.quality.checks import run_validation
    run_id = uuid.uuid4().hex[:10]
    t0 = time.time()
    res = {"run_id": run_id}
    res["ingestion"] = run_ingestion(force=force_ingest)
    changed = any(r.get("status") == "success" for r in res["ingestion"]) or force_ingest
    if changed or not _state():
        res["geography"] = build_geography()
        res["normalization"] = run_normalization()
        res["features"] = run_features()
    res["models"] = run_models(force_retrain)
    res["validation"] = run_validation()
    res["seconds"] = round(time.time() - t0, 1)
    with db.session() as con:
        con.execute("INSERT INTO audit_log VALUES (?,?,?,?,?)",
                    [raw.utc_now_iso(), "pipeline", "pipeline_run", run_id,
                     json.dumps({"seconds": res["seconds"], "retrain": res["models"]["retrain"]}, default=str)])
    return res


def schedule() -> None:  # pragma: no cover - long-running
    """Daily run at THARA_SCHEDULE_AT (UTC) with lock, retry/backoff and a status file (see scheduler.py)."""
    from thara.pipeline.scheduler import serve
    serve(run_all)


def _run_stage(a):
    if a.command == "ingest":
        from thara.pipeline.ingest import run_ingestion
        return run_ingestion(a.datasets, force=a.force)
    if a.command == "normalize":
        from thara.geo.build import build_geography
        from thara.normalize.datasets import run_normalization
        build_geography()
        return run_normalization(a.datasets)
    if a.command == "features":
        from thara.features.build import run_features
        return run_features()
    if a.command == "models":
        return run_models(a.force_retrain)
    if a.command == "quality":
        from thara.quality.checks import run_validation
        return run_validation()
    raise ValueError(a.command)


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    ap = argparse.ArgumentParser(prog="thara")
    ap.add_argument("command", choices=["all", "ingest", "check", "normalize", "features", "models", "quality",
                                        "schedule", "discover"])
    ap.add_argument("--force", action="store_true", help="force re-download")
    ap.add_argument("--force-retrain", action="store_true")
    ap.add_argument("--datasets", nargs="*")
    a = ap.parse_args(argv)
    writes = a.command in ("all", "ingest", "normalize", "features", "models", "quality")
    if writes:
        from thara.pipeline.scheduler import PipelineLocked, pipeline_lock, run_once
    db.init_schema()
    if a.command == "all":
        try:
            r = run_once(lambda: run_all(a.force, a.force_retrain))
        except PipelineLocked as e:
            raise SystemExit(f"not started: {e}")
    elif writes:
        try:
            with pipeline_lock():
                r = _run_stage(a)
        except PipelineLocked as e:
            raise SystemExit(f"not started: {e}")
    elif a.command == "check":
        from thara.pipeline.ingest import check_sources
        r = check_sources()
    elif a.command == "discover":
        from thara.ingest.connectors.hdx import search_country
        r = [{"name": p["name"], "modified": p.get("metadata_modified")} for p in search_country("sdn")]
    else:
        schedule()
        return
    print(json.dumps(r, indent=2, default=str)[:20000])


if __name__ == "__main__":
    main()
