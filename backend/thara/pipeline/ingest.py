"""Ingestion orchestration: check → download → integrity → record run."""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone

import pandas as pd

from thara.ingest.connectors import get_connector
from thara.registry.sources import DATASETS, SOURCES, DatasetSpec
from thara.storage import db, raw

log = logging.getLogger(__name__)


def sync_registry() -> None:
    """Upsert registry metadata into the DB, preserving runtime status columns."""
    db.init_schema()
    with db.session() as con:
        src = pd.DataFrame([s.__dict__ for s in SOURCES])
        db.replace_table_rows(con, "data_sources", src)
        existing = con.execute("SELECT * FROM datasets").df()
        recs = pd.DataFrame([d.to_record() for d in DATASETS])
        runtime_cols = ["last_retrieved_at", "last_snapshot", "last_status", "last_error", "publication_date",
                        "observation_start", "observation_end", "n_observations", "geographic_coverage"]
        if len(existing):
            recs = recs.merge(existing[["dataset_id"] + runtime_cols], on="dataset_id", how="left")
        db.replace_table_rows(con, "datasets", recs)


def is_due(spec: DatasetSpec) -> bool:
    snap = raw.latest_snapshot(spec.dataset_id)
    if not snap:
        return True
    last = datetime.fromisoformat(snap.manifest["retrieved_at"])
    return datetime.now(timezone.utc) - last >= timedelta(days=spec.update_policy_days)


def run_ingestion(dataset_ids: list[str] | None = None, force: bool = False,
                  respect_policy: bool = True) -> list[dict]:
    sync_registry()
    run_id = uuid.uuid4().hex[:12]
    results = []
    for spec in DATASETS:
        if dataset_ids and spec.dataset_id not in dataset_ids:
            continue
        if not dataset_ids and not spec.enabled:
            continue
        started = raw.utc_now_iso()
        if respect_policy and not force and not is_due(spec):
            results.append({"dataset_id": spec.dataset_id, "status": "not_due", "message":
                            f"update policy {spec.update_policy_days}d not elapsed"})
            continue
        log.info("ingesting %s", spec.dataset_id)
        res = get_connector(spec).fetch(force=force)
        finished = raw.utc_now_iso()
        rec = {"run_id": run_id, "dataset_id": spec.dataset_id, "started_at": started,
               "finished_at": finished, "status": res.status,
               "snapshot": res.snapshot.stamp if res.snapshot else None, "changed": res.changed,
               "n_files": res.n_files, "bytes": res.bytes, "message": res.message[:2000]}
        with db.session() as con:
            con.execute("INSERT INTO ingestion_runs VALUES (?,?,?,?,?,?,?,?,?,?)", list(rec.values()))
            if res.status in ("success", "unchanged"):
                con.execute("UPDATE datasets SET last_retrieved_at=?, last_snapshot=?, last_status=?, "
                            "last_error=NULL, publication_date=? WHERE dataset_id=?",
                            [res.snapshot.manifest.get("retrieved_at"), res.snapshot.stamp, res.status,
                             str(res.snapshot.manifest.get("publication_date") or ""), spec.dataset_id])
            else:
                con.execute("UPDATE datasets SET last_status=?, last_error=? WHERE dataset_id=?",
                            [res.status, res.message[:2000], spec.dataset_id])
        results.append(rec)
        log.info("%s → %s %s", spec.dataset_id, res.status, res.message)
    return results


def check_sources() -> list[dict]:
    out = []
    for spec in DATASETS:
        c = get_connector(spec).check()
        out.append({"dataset_id": c.dataset_id, "available": c.available, "access": c.access,
                    "detail": c.detail, "enabled": spec.enabled})
    return out
