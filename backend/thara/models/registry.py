"""Model-run registry: versions, evaluations and predictions with full reproducibility metadata."""
from __future__ import annotations

import json
import subprocess

import numpy as np
import pandas as pd

from thara.config import REPO_ROOT
from thara.features.definitions import FEATURE_VERSION
from thara.storage import db, raw


def code_revision() -> str:
    try:
        rev = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, capture_output=True,
                             text=True, timeout=10).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain"], cwd=REPO_ROOT, capture_output=True, text=True,
                               timeout=10).stdout.strip()
        return (rev or "uncommitted") + ("+dirty" if dirty else "")
    except Exception:
        return "unknown"


def dataset_snapshot(dataset_ids: list[str]) -> str:
    snaps = {d: (raw.latest_snapshot(d).stamp if raw.latest_snapshot(d) else None) for d in dataset_ids}
    return json.dumps(snaps, sort_keys=True)


def _json(o) -> str:
    def conv(x):
        if isinstance(x, (np.integer,)):
            return int(x)
        if isinstance(x, (np.floating,)):
            return None if np.isnan(x) else float(x)
        if isinstance(x, (pd.Timestamp,)):
            return x.isoformat()
        return str(x)
    return json.dumps(o, default=conv, sort_keys=True)


def _archive_superseded(con, model_id: str, version: str) -> None:
    """`model_versions` / `model_evaluations` / `model_predictions` hold the CURRENT version of each model only.
    When a new version is registered, the previous version's registry row and evaluations are moved to
    `model_version_history` / `model_evaluation_history` (kept for audit); its predictions are dropped."""
    old = con.execute("SELECT count(*) FROM model_versions WHERE model_id=? AND version<>?", [model_id, version]).fetchone()[0]
    if not old:
        return
    for src, dst in (("model_versions", "model_version_history"), ("model_evaluations", "model_evaluation_history")):
        con.execute(f"CREATE TABLE IF NOT EXISTS {dst} AS SELECT *, ''::VARCHAR AS superseded_at FROM {src} WHERE false")
        con.execute(f"INSERT INTO {dst} SELECT *, ? FROM {src} WHERE model_id=? AND version<>?",
                    [raw.utc_now_iso(), model_id, version])
        con.execute(f"DELETE FROM {src} WHERE model_id=? AND version<>?", [model_id, version])
    con.execute("DELETE FROM model_predictions WHERE model_id=? AND version<>?", [model_id, version])
    con.execute("INSERT INTO audit_log VALUES (?,?,?,?,?)",
                [raw.utc_now_iso(), "pipeline", "model_version_superseded", model_id, _json({"new_version": version})])


def register_model(model_id: str, version: str, name: str, family: str, *, status: str, research_grade: str,
                   datasets: list[str], hyperparameters: dict, seed: int, training_period: str, n_train: int,
                   target: str, features: list[str], validation_strategy: str, horizon: str, notes: str = "") -> None:
    rec = dict(model_id=model_id, version=version, name=name, family=family, status=status,
               research_grade=research_grade, trained_at=raw.utc_now_iso(), dataset_snapshot=dataset_snapshot(datasets),
               feature_version=FEATURE_VERSION, hyperparameters=_json(hyperparameters), random_seed=seed,
               code_revision=code_revision(), training_period=training_period, n_train=int(n_train), target=target,
               features=", ".join(features), validation_strategy=validation_strategy, horizon=horizon, notes=notes)
    with db.session() as con:
        _archive_superseded(con, model_id, version)
        db.replace_table_rows(con, "model_versions", pd.DataFrame([rec]), "model_id=? AND version=?",
                              [model_id, version])
        con.execute("INSERT INTO audit_log VALUES (?,?,?,?,?)",
                    [raw.utc_now_iso(), "pipeline", "model_trained", f"{model_id}@{version}",
                     _json({"seed": seed, "n_train": n_train})])


def record_evaluations(model_id: str, version: str, rows: list[dict]) -> None:
    now = raw.utc_now_iso()
    recs = []
    for r in rows:
        for metric, value in r["metrics"].items():
            if metric == "n" or value is None or (isinstance(value, float) and np.isnan(value)):
                continue
            recs.append(dict(model_id=model_id, version=version, split_strategy=r["split_strategy"],
                             fold=r.get("fold", "all"), segment=r.get("segment", "all"), metric=metric,
                             value=float(value), n=int(r["metrics"].get("n", 0)), created_at=now))
    with db.session() as con:
        db.replace_table_rows(con, "model_evaluations", pd.DataFrame(recs), "model_id=? AND version=?",
                              [model_id, version])


def record_predictions(model_id: str, version: str, df: pd.DataFrame) -> None:
    df = df.copy()
    df["model_id"], df["version"], df["created_at"] = model_id, version, raw.utc_now_iso()
    for c in ("probabilities", "contributions", "inputs_available"):
        if c in df:
            df[c] = df[c].map(lambda v: v if isinstance(v, str) or v is None else _json(v))
    cols = ["model_id", "version", "geographic_id", "geographic_level", "target", "issue_date",
            "target_period_start", "target_period_end", "horizon_months", "point", "lower", "upper", "interval_level",
            "probabilities", "contributions", "inputs_available", "data_completeness", "observation_status",
            "data_nature", "created_at"]
    for c in cols:
        if c not in df:
            df[c] = None
    with db.session() as con:
        db.replace_table_rows(con, "model_predictions", df[cols], "model_id=? AND version=?", [model_id, version])


def store_artifact(name: str, df: pd.DataFrame) -> None:
    """Analytical artefacts (calibration tables, correlations, backtests) → DuckDB table + parquet."""
    from thara.config import settings
    out = settings.analytical_dir / "models"
    out.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out / f"{name}.parquet", index=False)
    with db.session() as con:
        con.register("_a", df)
        con.execute(f"CREATE OR REPLACE TABLE art_{name} AS SELECT * FROM _a")
        con.unregister("_a")
