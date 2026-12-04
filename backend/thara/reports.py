"""Generate reproducible Markdown reports from the database.

    python -m thara.reports          # writes docs/generated/*.md

Everything in docs/generated is derived from the live database so audit numbers
are never hand-typed.
"""
from __future__ import annotations

import json

import pandas as pd

from thara.config import REPO_ROOT
from thara.quality.checks import dataset_freshness, locality_coverage
from thara.registry.sources import DATASETS, SOURCES
from thara.storage import db, raw

OUT = REPO_ROOT / "docs" / "generated"


def _md(df: pd.DataFrame, floatfmt: int = 4) -> str:
    if df.empty:
        return "_(none)_\n"
    d = df.copy()
    for c in d.columns:
        if pd.api.types.is_float_dtype(d[c]):
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{v:.{floatfmt}f}")
    def cell(v) -> str:
        if v is None or (not isinstance(v, str) and pd.isna(v)):
            return ""
        s = str(v)
        return "" if s in ("nan", "None", "NaT") else s.replace("|", "/").replace("\n", " ")
    head = "| " + " | ".join(map(str, d.columns)) + " |\n|" + "---|" * len(d.columns) + "\n"
    return head + "".join("| " + " | ".join(cell(v) for v in r) + " |\n" for r in d.itertuples(index=False))


def data_inventory() -> str:
    with db.session(read_only=True) as con:
        ds = con.execute("""SELECT dataset_id, source_id, access, enabled, license, last_status, last_snapshot,
                                   observation_start, observation_end, n_observations, update_policy_days
                            FROM datasets ORDER BY source_id, dataset_id""").df()
        runs = con.execute("""SELECT dataset_id, status, count(*) n FROM ingestion_runs GROUP BY 1,2 ORDER BY 1,2""").df()
        obs = con.execute("""SELECT dataset_id, data_nature, missingness_status, count(*) n FROM observations
                             GROUP BY 1,2,3 ORDER BY 1,2,3""").df()
    files = []
    for spec in DATASETS:
        s = raw.latest_snapshot(spec.dataset_id)
        if s:
            for f in s.manifest.get("files", []):
                files.append({"dataset_id": spec.dataset_id, "snapshot": s.stamp, "file": f.get("filename"),
                              "bytes": f.get("bytes"), "sha256": str(f.get("sha256", ""))[:16] + "…",
                              "url": f.get("url")})
    src = pd.DataFrame([{"source_id": s.source_id, "provider": s.provider, "name": s.name, "homepage": s.homepage,
                         "access": s.access, "notes": s.notes} for s in SOURCES])
    spec = pd.DataFrame([{"dataset_id": d.dataset_id, "access": d.access, "enabled": d.enabled,
                          "limitations": d.limitations} for d in DATASETS if not d.enabled])
    return (f"# Data inventory (generated {raw.utc_now_iso()})\n\n## Sources\n\n{_md(src)}\n"
            f"## Datasets\n\n{_md(ds)}\n## Not run (disabled / credentials required)\n\n{_md(spec)}\n"
            f"## Ingestion runs\n\n{_md(runs)}\n## Raw files (latest snapshot)\n\n{_md(pd.DataFrame(files))}\n"
            f"## Observations by nature and missingness\n\n{_md(obs)}\n")


def model_metrics() -> str:
    with db.session(read_only=True) as con:
        mv = con.execute("""SELECT model_id, version, family, status, research_grade, n_train, training_period,
                                   validation_strategy FROM model_versions ORDER BY family, model_id""").df()
        cv = con.execute("SELECT * FROM art_model_a_cv_summary ORDER BY split_strategy, mae").df()
        ev = con.execute("""SELECT model_id, split_strategy, segment, metric,
                                   sum(value * greatest(coalesce(n,1),1)) / sum(greatest(coalesce(n,1),1)) value,
                                   sum(n) n
                            FROM model_evaluations WHERE value IS NOT NULL GROUP BY 1,2,3,4 ORDER BY 1,2,3,4""").df()
        diag = con.execute("SELECT model_id, hyperparameters FROM model_versions WHERE model_id LIKE 'model_b_%'").df()
        moran = con.execute("SELECT round, quantity, I, p_value FROM art_model_c_morans_i ORDER BY round, quantity").df()
        lag = con.execute("SELECT * FROM art_model_d_lag_correlations").df()
        sens = con.execute("SELECT * FROM art_model_b_prior_sensitivity").df()
        bvp = con.execute("SELECT * FROM art_model_b_vs_persistence ORDER BY target, metric").df()
        lisa = con.execute("""SELECT round, quantity, count(p_value)::INTEGER tests, sum((p_value < 0.05)::INT)::INTEGER p_lt_005,
                                     sum(significant_fdr::INT)::INTEGER fdr_significant,
                                     sum((cluster='High-High')::INT)::INTEGER high_high, sum((cluster='Low-Low')::INT)::INTEGER low_low
                              FROM art_model_c_lisa GROUP BY 1, 2 ORDER BY 1, 2""").df()
        econf = con.execute("""SELECT model_id, segment, metric, value FROM model_evaluations
                               WHERE model_id LIKE 'model_e_%' AND metric LIKE 'interval_%' ORDER BY 1, 2, 3""").df()
        sel = con.execute("SELECT * FROM art_model_e_selection_bias").df()
    d = [{"model_id": r.model_id, **json.loads(r.hyperparameters).get("diagnostics", {})} for r in diag.itertuples()]
    return (f"# Model registry and validation metrics (generated {raw.utc_now_iso()})\n\n"
            f"## Registered models\n\n{_md(mv)}\n## Model A cross-validation summary\n\n{_md(cv)}\n"
            f"## Model B vs persistence (same rows, rolling origin; threshold: share ≥ 20%, decision at p ≥ 0.5)\n\n"
            f"{_md(bvp)}\n"
            f"## Model B MCMC diagnostics\n\n{_md(pd.DataFrame(d))}\n## Model B prior sensitivity\n\n{_md(sens)}\n"
            f"## Model C Moran's I\n\n{_md(moran)}\n"
            f"## Model C local Moran's I (LISA): significant localities per round\n\n{_md(lisa)}\n"
            f"## Model D lag correlations\n\n{_md(lag)}\n"
            f"## Model E interval calibration (80%; sequential conformal vs model intervals, same rows)\n\n"
            f"{_md(econf.pivot_table(index=['model_id', 'segment'], columns='metric', values='value').reset_index())}\n"
            f"## Model E reporting gaps and selection bias\n\n{_md(sel)}\n"
            f"## All pooled evaluation metrics\n\n{_md(ev)}\n")


def coverage_report() -> str:
    cov = locality_coverage()
    fr = dataset_freshness()
    summ = cov.observation_status.value_counts().rename_axis("status").reset_index(name="localities")
    dom = pd.DataFrame({"domain": [c[3:] for c in cov.columns if c.startswith("ok_")],
                        "localities_current": [int(cov[c].sum()) for c in cov.columns if c.startswith("ok_")]})
    worst = cov.sort_values("coverage_score").head(40)[["geo_id", "name_en", "adm1_id", "observation_status",
                                                          "missing_domains"]]
    return (f"# Coverage and freshness (generated {raw.utc_now_iso()})\n\n## Locality observation status\n\n{_md(summ)}\n"
            f"## Localities with current data, by domain (of {len(cov)})\n\n{_md(dom)}\n"
            f"## Least observed localities\n\n{_md(worst)}\n## Dataset freshness\n\n{_md(fr)}\n")


def run() -> list[str]:
    OUT.mkdir(parents=True, exist_ok=True)
    written = []
    for name, fn in (("data_inventory.md", data_inventory), ("model_metrics.md", model_metrics),
                     ("coverage.md", coverage_report)):
        (OUT / name).write_text(fn(), encoding="utf-8")
        written.append(str(OUT / name))
    return written


if __name__ == "__main__":  # pragma: no cover
    print(run())
