"""THARA REST API (FastAPI). Interactive docs at /docs, OpenAPI at /openapi.json.

Every response that carries numbers also carries provenance (source, dates) and a
`data_nature` label distinguishing observations, official assessments/projections,
model estimates and hypothetical scenarios.
"""
from __future__ import annotations

import json
import math
from datetime import date
from functools import lru_cache
from typing import Any, Literal

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field

from thara.api.security import AccessControl, cors_origins
from thara.config import PROCESSING_VERSION
from thara.features.definitions import FEATURE_VERSION, feature_records
from thara.storage import db

app = FastAPI(title="THARA API", version="1.0.0",
              description="Sudan food-security intelligence & predictive humanitarian modelling. "
                          "Model outputs are estimates, never official IPC classifications.")
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(AccessControl)  # optional API key + POST rate limit (see thara/api/security.py)
# CORS is added last so it is outermost: preflights and 401/429 responses still carry CORS headers.
app.add_middleware(CORSMiddleware, allow_origins=cors_origins(), allow_methods=["GET", "POST"],
                   allow_headers=["Content-Type", "X-API-Key", "Authorization"])

DISCLAIMER = ("Model-generated values are statistical estimates with uncertainty. They are not IPC "
              "classifications and cannot establish famine, which requires IPC protocols and FRC review.")


# ---------------------------------------------------------------- helpers
def _clean(v):
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)):
        return None
    if isinstance(v, (np.floating,)):
        return None if np.isnan(v) else float(v)
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (pd.Timestamp, date)):
        return str(v)[:10]
    if v is pd.NaT:
        return None
    return v


def records(df: pd.DataFrame, json_cols: tuple[str, ...] = ()) -> list[dict]:
    out = []
    for r in df.to_dict("records"):
        rec = {k: _clean(v) for k, v in r.items()}
        for c in json_cols:
            if isinstance(rec.get(c), str):
                try:
                    rec[c] = json.loads(rec[c])
                except ValueError:
                    pass
        out.append(rec)
    return out


def q(sql: str, params: list | None = None) -> pd.DataFrame:
    with db.session(read_only=True) as con:
        return con.execute(sql, params or []).df()


def read_parquet(path) -> pd.DataFrame:
    """Read a parquet file with DuckDB (keeps the deployed API free of the large pyarrow dependency)."""
    import duckdb
    with duckdb.connect() as con:
        return con.execute("SELECT * FROM read_parquet(?)", [str(path)]).df()


def table_exists(name: str) -> bool:
    return not q("SELECT 1 FROM information_schema.tables WHERE table_name=?", [name]).empty


def page(df: pd.DataFrame, limit: int, offset: int, json_cols=()) -> dict:
    return {"total": int(len(df)), "limit": limit, "offset": offset,
            "items": records(df.iloc[offset: offset + limit], json_cols)}


# ---------------------------------------------------------------- meta
@app.get("/api/v1/health")
def health():
    from thara.pipeline.scheduler import read_status
    st = read_status()
    pipe = {k: st.get(k) for k in ("state", "last_success", "last_attempt", "consecutive_failures", "last_error",
                                   "next_run", "scheduler")} if st else None
    return {"status": "ok", "processing_version": PROCESSING_VERSION, "feature_version": FEATURE_VERSION,
            "pipeline": pipe}


@app.get("/api/v1/overview")
def overview():
    nat = q("""SELECT indicator, value, reporting_period_start ps, reporting_period_end pe, publication_date,
                      data_nature, json_extract_string(attributes,'$.analysis') analysis,
                      json_extract_string(attributes,'$.validity_period') validity, source_url
               FROM observations WHERE dataset_id='ipc_sdn' AND geographic_level='adm0'
               AND indicator IN ('ipc_population_analyzed','ipc_phase3plus_population','ipc_phase4_population',
                                 'ipc_phase5_population','ipc_phase3plus_share')""")
    latest_analysis = nat.sort_values("publication_date").analysis.dropna().iloc[-1] if len(nat) else None
    cur = nat[(nat.analysis == latest_analysis)]
    ipc = {}
    for validity, g in cur.groupby("validity"):
        ipc[validity] = {"period": f"{str(g.ps.iloc[0])[:10]} – {str(g.pe.iloc[0])[:10]}",
                         "data_nature": g.data_nature.iloc[0],
                         **{r.indicator: _clean(r.value) for r in g.itertuples()}}
    hist = nat[(nat.validity == "current") & (nat.indicator == "ipc_phase3plus_population")].sort_values("ps")
    ds = q("""SELECT dataset_id, name, last_retrieved_at, observation_end, last_status, n_observations,
                     update_policy_days, access, enabled FROM datasets ORDER BY dataset_id""")
    models = q("""SELECT model_id, name, status, trained_at FROM model_versions WHERE status IN ('primary')""")
    fc = q("""SELECT p.model_id, p.target, p.issue_date, p.target_period_start, avg(p.point) mean_point,
                     count(*) n, avg(p.data_completeness) completeness,
                     sum(CASE WHEN json_extract(p.probabilities,'$.p_share_ge_20pct')::DOUBLE > 0.8 THEN 1 ELSE 0 END) n_high
              FROM model_predictions p WHERE p.model_id='model_b_bayes_phase3plus'
              GROUP BY 1,2,3,4""") if table_exists("model_predictions") else pd.DataFrame()
    gaps = q("SELECT dataset_id, check_name, status, detail, n_affected FROM data_quality_reports "
             "WHERE status IN ('warning','info') ORDER BY n_affected DESC LIMIT 12")
    from thara.quality.checks import locality_coverage
    cov = locality_coverage()
    return {
        "latest_ipc": {"analysis": latest_analysis, "source": "IPC (National IPC TWG) via HDX, CC0",
                       "source_url": nat.source_url.iloc[0] if len(nat) else None, "periods": ipc},
        "ipc_history_phase3plus": records(hist[["analysis", "ps", "pe", "value"]]),
        "geography": {"states": 18, "localities": int(q("SELECT count(*) n FROM geo_units WHERE level=2").n[0]),
                      "boundary_source": "OCHA COD-AB (Sudan IMWG)", "special_areas": ["Abyei PCA"]},
        "coverage": cov.observation_status.value_counts().to_dict(),
        "data_freshness": records(ds),
        "model_forecast_summary": records(fc),
        "primary_models": records(models),
        "critical_gaps": records(gaps),
        "disclaimer": DISCLAIMER,
    }


# ---------------------------------------------------------------- geography
@lru_cache(maxsize=4)
def _geojson(level: int) -> dict:
    df = q("SELECT geo_id, name_en, name_ar, adm1_id, adm1_name, population, area_km2, geometry_geojson "
           "FROM geo_units WHERE level=?", [level])
    feats = [{"type": "Feature", "id": r["geo_id"], "geometry": json.loads(r["geometry_geojson"]),
              "properties": {k: _clean(r[k]) for k in ("geo_id", "name_en", "name_ar", "adm1_id", "adm1_name",
                                                       "population", "area_km2")}} for r in df.to_dict("records")]
    return {"type": "FeatureCollection", "features": feats}


@app.get("/api/v1/geography/geojson")
def geography_geojson(level: int = Query(2, ge=0, le=2)):
    return _geojson(level)


@app.get("/api/v1/geography/states")
def states():
    return records(q("SELECT geo_id, name_en, name_ar, population, population_year, area_km2, centroid_lon, "
                     "centroid_lat, boundary_version FROM geo_units WHERE level=1 ORDER BY name_en"))


@app.get("/api/v1/geography/localities")
def localities(state: str | None = None):
    sql = ("SELECT geo_id, name_en, name_ar, adm1_id, adm1_name, population, population_year, area_km2, "
           "centroid_lon, centroid_lat FROM geo_units WHERE level=2")
    params = []
    if state:
        sql += " AND adm1_id=?"
        params.append(state)
    return records(q(sql + " ORDER BY adm1_name, name_en", params))


# ---------------------------------------------------------------- observations
@app.get("/api/v1/observations")
def observations(indicator: str | None = None, dataset_id: str | None = None, geo_id: str | None = None,
                 level: str | None = None, date_from: date | None = None, date_to: date | None = None,
                 data_nature: str | None = None, limit: int = Query(500, le=5000), offset: int = 0):
    where, params = ["1=1"], []
    for col, val in (("indicator", indicator), ("dataset_id", dataset_id), ("geographic_id", geo_id),
                     ("geographic_level", level), ("data_nature", data_nature)):
        if val:
            where.append(f"{col}=?")
            params.append(val)
    if date_from:
        where.append("observation_date >= ?")
        params.append(date_from)
    if date_to:
        where.append("observation_date <= ?")
        params.append(date_to)
    w = " AND ".join(where)
    total = int(q(f"SELECT count(*) n FROM observations WHERE {w}", params).n[0])
    df = q(f"SELECT * FROM observations WHERE {w} ORDER BY observation_date DESC, observation_id LIMIT ? OFFSET ?",
           params + [limit, offset])
    return {"total": total, "limit": limit, "offset": offset, "items": records(df, ("attributes",))}


@app.get("/api/v1/indicators")
def indicators(domain: str | None = None):
    sql = "SELECT i.*, (SELECT count(*) FROM observations o WHERE o.indicator=i.indicator) n FROM indicators i"
    return records(q(sql + (" WHERE domain=?" if domain else "") + " ORDER BY domain, indicator",
                     [domain] if domain else []))


@app.get("/api/v1/food-security/observations")
def fs_observations(level: Literal["adm0", "adm1", "adm2", "ipc_area"] = "adm2", analysis: str | None = None,
                    validity: str | None = None, source: Literal["ipc", "fewsnet"] = "ipc",
                    limit: int = Query(1000, le=10000), offset: int = 0):
    if source == "fewsnet":
        df = q("""SELECT geographic_id, geographic_name, geographic_level, value phase, reporting_period_start,
                         reporting_period_end, publication_date, data_nature, attributes FROM observations
                  WHERE dataset_id='fewsnet_ipc_sdn' ORDER BY reporting_period_start DESC""")
        return page(df, limit, offset, ("attributes",))
    sql = """SELECT geographic_id, geographic_name, geographic_level, geo_match_method, indicator, value, unit,
                    reporting_period_start, reporting_period_end, publication_date, data_nature, confidence_level,
                    json_extract_string(attributes,'$.analysis') analysis,
                    json_extract_string(attributes,'$.validity_period') validity,
                    json_extract_string(attributes,'$.adm1_id') adm1_id,
                    json_extract_string(attributes,'$.area_type') area_type,
                    json_extract(attributes,'$.component_geo_ids') component_geo_ids, source_url
             FROM observations WHERE dataset_id='ipc_sdn' AND geographic_level=?"""
    params: list[Any] = [level]
    if analysis:
        sql += " AND json_extract_string(attributes,'$.analysis')=?"
        params.append(analysis)
    if validity:
        sql += " AND json_extract_string(attributes,'$.validity_period')=?"
        params.append(validity)
    return page(q(sql + " ORDER BY reporting_period_start DESC, geographic_name, indicator, geographic_id, value", params), limit, offset,
                ("component_geo_ids",))


@app.get("/api/v1/food-security/analyses")
def ipc_analyses():
    return records(q("""SELECT json_extract_string(attributes,'$.analysis') analysis,
                               json_extract_string(attributes,'$.validity_period') validity,
                               min(reporting_period_start) ps, max(reporting_period_end) pe,
                               count(DISTINCT geographic_name) n_units, any_value(data_nature) data_nature
                        FROM observations WHERE dataset_id='ipc_sdn' AND indicator='ipc_phase3plus_share'
                        AND geographic_level IN ('adm2','ipc_area') GROUP BY 1,2 ORDER BY ps"""))


def _predictions(model_id: str, json_cols=("probabilities", "contributions", "inputs_available")) -> list[dict]:
    df = q("""SELECT p.*, g.name_en, g.adm1_name FROM model_predictions p LEFT JOIN geo_units g
              ON g.geo_id = p.geographic_id WHERE p.model_id=? ORDER BY p.point DESC""", [model_id])
    return records(df, json_cols)


@app.get("/api/v1/food-security/forecasts")
def fs_forecasts():
    prim = q("SELECT model_id, name, status, version FROM model_versions WHERE status='primary' "
             "AND family LIKE 'food_security%'")
    out = {}
    for r in prim.itertuples():
        out[r.model_id] = {"name": r.name, "version": r.version, "predictions": _predictions(r.model_id)}
    return {"models": out, "data_nature": "model_estimate", "disclaimer": DISCLAIMER}


@app.get("/api/v1/famine-risk/estimates")
def famine_risk():
    p3 = _predictions("model_b_bayes_phase3plus")
    p4 = {r["geographic_id"]: r for r in _predictions("model_b_bayes_phase4plus")}
    for r in p3:
        o = p4.get(r["geographic_id"], {})
        r["phase4plus"] = {k: o.get(k) for k in ("point", "lower", "upper", "probabilities")}
    sens = records(q("SELECT * FROM art_model_b_prior_sensitivity")) if table_exists("art_model_b_prior_sensitivity") else []
    miss = records(q("SELECT * FROM art_model_b_missing_evidence")) if table_exists("art_model_b_missing_evidence") else []
    coefs = records(q("SELECT * FROM art_model_b_bayes_phase3plus_coefficients"))
    return {"estimates": p3, "prior_sensitivity": sens, "missing_evidence": miss, "coefficients": coefs,
            "data_nature": "model_estimate",
            "interpretation": "P(Phase 3+ share ≥ 20%) is the model probability that a locality's population "
                              "distribution would meet the IPC 20% area threshold for Phase 3. Phase 4+ outputs "
                              "indicate severity risk. " + DISCLAIMER}


# ---------------------------------------------------------------- agriculture / environment
@app.get("/api/v1/agriculture/stress")
def agri_stress(geo_id: str | None = None, month: str | None = None):
    if geo_id:
        df = q("""SELECT m.geo_id, m.month, m.rain_1m_pct, m.rain_3m_pct, m.rain_season_pct, m.drought_persistence,
                         m.ndvi_pct, m.ndvi_season_pct, m.fpar_crop_z, m.fpar_crop_season_z, m.spi3_crop,
                         m.cereal_prod_anom, e.env_stress_index FROM features_adm2_monthly m
                  LEFT JOIN art_model_d_env_stress e ON e.geo_id=m.geo_id AND e.month=m.month
                  WHERE m.geo_id=? ORDER BY m.month""", [geo_id])
        return {"series": records(df)}
    if not month:
        month = str(q("SELECT max(month) m FROM features_adm2_monthly WHERE rain_1m_pct IS NOT NULL").m[0])[:10]
    df = q("""SELECT m.geo_id, g.name_en, g.adm1_name, m.month, m.rain_1m_pct, m.rain_3m_pct, m.rain_season_pct,
                     m.drought_persistence, m.ndvi_pct, m.ndvi_season_pct, e.env_stress_index
              FROM features_adm2_monthly m JOIN geo_units g ON g.geo_id=m.geo_id
              LEFT JOIN art_model_d_env_stress e ON e.geo_id=m.geo_id AND e.month=m.month
              WHERE m.month=?""", [month])
    lag = records(q("SELECT * FROM art_model_d_lag_correlations"))
    nat = records(q("""SELECT month, avg(rain_3m_pct) rain_3m_pct, avg(ndvi_pct) ndvi_pct FROM features_adm2_monthly
                       WHERE month >= '2018-01-01' GROUP BY 1 ORDER BY 1"""))
    fao = records(q("""SELECT indicator, observation_date, value, unit, geographic_name, geographic_level,
                              quality_score FROM observations WHERE dataset_id IN ('faostat_qcl_sdn','faostat_bulk_qcl')
                       AND indicator IN ('fao_production__sorghum','fao_production__millet','fao_production__wheat',
                                         'fao_area_harvested__sorghum','fao_yield__sorghum')
                       ORDER BY observation_date"""))
    crop_nat = records(q("""SELECT month, avg(fpar_crop_z) fpar_crop_z, avg(spi3_crop) spi3_crop,
                                   count(fpar_crop_z) n_localities FROM features_adm2_monthly
                            WHERE month >= '2018-01-01' GROUP BY 1 ORDER BY 1""")) \
        if "fpar_crop_z" in q("SELECT * FROM features_adm2_monthly LIMIT 0").columns else []
    mask_cmp = records(q("SELECT * FROM art_model_d_mask_comparison ORDER BY all_land_variable, lag_months")) \
        if table_exists("art_model_d_mask_comparison") else []
    return {"month": month, "localities": records(df), "lag_correlations": lag, "national_series": nat,
            "cropland_national_series": crop_nat, "mask_comparison": mask_cmp,
            "fao_production": fao, "state_production": state_production(),
            "source": "WFP/CHC CHIRPS & NASA MODIS aggregates (HDX); JRC ASAP (cropland-masked); FAOSTAT; "
                      "FEWS NET FDW (Ministry of Agriculture / FAO CFSAM)",
            "note": "Environmental anomalies are not food-insecurity measures."}


def state_production() -> list[dict]:
    """State sorghum + millet production (current state boundaries, 2013→) with its anomaly vs the previous five
    years. Empty when the FEWS NET crop dataset has not been processed."""
    from thara.config import settings
    path = settings.processed_dir / "fewsnet_crop_production_sdn" / "state_staple_production.parquet"
    if not path.exists():
        return []
    d = read_parquet(path)
    names = q("SELECT geo_id, name_en FROM geo_units WHERE level=1")
    d = d.merge(names, on="geo_id", how="left").sort_values(["geo_id", "ag_year"])
    d = d.rename(columns={"t_all": "staple_tonnes", "t": "compared_tonnes", "baseline": "baseline_tonnes"})
    return records(d[["geo_id", "name_en", "ag_year", "staple_tonnes", "compared_tonnes", "baseline_tonnes",
                      "crops", "log_anomaly"]])


# ---------------------------------------------------------------- markets
@app.get("/api/v1/markets/prices")
def market_prices(commodity: str = "Sorghum", pricetype: str = "Retail", market_id: int | None = None):
    from thara.config import settings
    mp = read_parquet(settings.processed_dir / "wfp_food_prices_sdn" / "market_prices.parquet")
    sub = mp[(mp.commodity == commodity) & (mp.pricetype == pricetype)]
    if market_id:
        sub = sub[sub.market_id == market_id]
    markets = sub.groupby(["market_id", "market", "adm1_id", "admin1", "latitude", "longitude"]).agg(
        last_month=("month", "max"), n=("price", "size")).reset_index()
    series = sub[["month", "market_id", "market", "price_per_unit", "usd_per_unit", "base_unit"]].sort_values("month")
    ind = q("SELECT * FROM art_model_e_price_indicators WHERE commodity=? ORDER BY month", [commodity]) \
        if table_exists("art_model_e_price_indicators") else pd.DataFrame()
    fc = q("SELECT * FROM art_model_e_forecasts WHERE commodity=?", [commodity]) \
        if table_exists("art_model_e_forecasts") else pd.DataFrame()
    sel = q("SELECT * FROM art_model_e_selection_bias WHERE commodity=?", [commodity]) \
        if table_exists("art_model_e_selection_bias") else pd.DataFrame()
    gaps = q("SELECT * EXCLUDE (adm2_id) FROM art_model_e_reporting_gaps WHERE commodity=? ORDER BY gap_start", [commodity]) \
        if table_exists("art_model_e_reporting_gaps") else pd.DataFrame()
    return {"commodity": commodity, "pricetype": pricetype,
            "commodities": sorted(mp.commodity.unique().tolist()), "markets": records(markets),
            "series": records(series), "national_indicators": records(ind), "forecast": records(fc),
            "selection_bias": (records(sel)[0] if len(sel) else None), "reporting_gaps": records(gaps),
            "source": "WFP VAM food prices (HDX, CC BY-IGO)",
            "affordability_note": "ration_cost_* is a PRICE-BASED PROXY (13.5 kg cereal/person/month); no income "
                                  "data are available, so true affordability is not estimated."}


# ---------------------------------------------------------------- plain-language report
@app.get("/api/v1/report")
def report():
    """Facts behind the plain-language situation report. Every figure is taken from the same tables as the
    specialist pages; nothing is computed here that is not shown elsewhere. The frontend writes the sentences."""
    ov = overview()
    li = ov["latest_ipc"]
    cur = li["periods"].get("current", {})
    hist = ov["ipc_history_phase3plus"]
    prev = hist[-2] if len(hist) >= 2 else None
    # state shares: a state may be published in several parts, so add populations before dividing
    st = q("""SELECT o.geographic_id geo_id, g.name_en, g.name_ar, o.indicator, sum(o.value) v
              FROM observations o JOIN geo_units g ON g.geo_id = o.geographic_id
              WHERE o.dataset_id='ipc_sdn' AND o.geographic_level='adm1'
                AND json_extract_string(o.attributes,'$.analysis') = ?
                AND json_extract_string(o.attributes,'$.validity_period') = 'current'
                AND o.indicator IN ('ipc_phase3plus_population','ipc_population_analyzed','ipc_phase4_population')
                AND o.value IS NOT NULL
              GROUP BY ALL""", [li["analysis"]])
    states = []
    if len(st):
        w = st.pivot_table(index=["geo_id", "name_en", "name_ar"], columns="indicator", values="v").reset_index()
        w = w[w.ipc_population_analyzed > 0]
        w["share"] = w.ipc_phase3plus_population / w.ipc_population_analyzed
        states = records(w.sort_values("share", ascending=False).rename(columns={
            "ipc_phase3plus_population": "phase3plus_population", "ipc_phase4_population": "phase4_population",
            "ipc_population_analyzed": "population_analyzed"}))
    # model outlook (Model B, latest issue)
    model = None
    if table_exists("model_predictions"):
        p = q("""SELECT p.geographic_id geo_id, g.name_en, g.name_ar, s.name_en state_en, s.name_ar state_ar,
                        p.issue_date, p.target_period_start, p.point, p.lower, p.upper,
                        json_extract(p.probabilities,'$.p_share_ge_20pct')::DOUBLE p20, p.data_completeness
                 FROM model_predictions p JOIN geo_units g ON g.geo_id = p.geographic_id
                 LEFT JOIN geo_units s ON s.geo_id = g.adm1_id
                 WHERE p.model_id='model_b_bayes_phase3plus'
                   AND p.issue_date = (SELECT max(issue_date) FROM model_predictions
                                       WHERE model_id='model_b_bayes_phase3plus')""")
        if len(p):
            model = {"issue_date": _clean(p.issue_date.iloc[0]), "target_period_start": _clean(p.target_period_start.iloc[0]),
                     "n": int(len(p)), "n_high": int((p.p20 > 0.8).sum()),
                     "mean_completeness": _clean(p.data_completeness.mean()),
                     "top": records(p.sort_values("point", ascending=False).head(5))}
    # sorghum prices: latest month with a year-on-year change
    prices = None
    if table_exists("art_model_e_price_indicators"):
        pi = q("""SELECT month, price_sdg, yoy_inflation, n_markets FROM art_model_e_price_indicators
                  WHERE commodity='Sorghum' AND yoy_inflation IS NOT NULL ORDER BY month DESC LIMIT 1""")
        prices = records(pi)[0] if len(pi) else None
    # displacement: the DTM overview series only (operations are never summed)
    dtm = q("""SELECT observation_date, json_extract_string(attributes,'$.operation') operation, sum(value) idps
               FROM observations WHERE dataset_id='iom_dtm_sdn' AND geographic_level='adm2'
               AND json_extract_string(attributes,'$.reason')='Conflict'
               AND observation_date = (SELECT max(observation_date) FROM observations
                                       WHERE dataset_id='iom_dtm_sdn' AND geographic_level='adm2')
               GROUP BY 1, 2 ORDER BY idps DESC LIMIT 1""")
    displacement = records(dtm)[0] if len(dtm) else None
    # harvest: latest season's state staple production vs the previous five years
    sp = pd.DataFrame(state_production())
    harvest = None
    if len(sp) and sp.log_anomaly.notna().any():
        y = int(sp[sp.log_anomaly.notna()].ag_year.max())
        last = sp[(sp.ag_year == y) & sp.log_anomaly.notna()]
        harvest = {"ag_year": y, "n_states": int(len(last)), "n_below": int((last.log_anomaly < 0).sum()),
                   "median_change": _clean(float(np.expm1(last.log_anomaly.median())))}
    nut = q("""SELECT indicator, value, json_extract_string(attributes,'$.planning_year') yr, dataset_id
               FROM observations WHERE (dataset_id='s3m_ii_sdn_2018' AND geographic_level='adm0'
                                        AND indicator IN ('s3m_wasting_whz','s3m_stunting_haz'))
                 OR (dataset_id='unicef_gam_caseload_sdn'
                     AND indicator IN ('nutrition_u5_gam_caseload','nutrition_u5_sam_caseload'))""")
    nutrition = None
    if len(nut):
        s3 = nut[nut.dataset_id == "s3m_ii_sdn_2018"].set_index("indicator").value
        cl = nut[nut.dataset_id == "unicef_gam_caseload_sdn"]
        yr = cl.yr.max() if len(cl) else None
        tot = cl[cl.yr == yr].groupby("indicator").value.sum()
        nutrition = {"s3m_year": 2018, "wasting_pct": _clean(s3.get("s3m_wasting_whz")),
                     "stunting_pct": _clean(s3.get("s3m_stunting_haz")), "caseload_year": yr,
                     "gam_caseload": _clean(tot.get("nutrition_u5_gam_caseload")),
                     "sam_caseload": _clean(tot.get("nutrition_u5_sam_caseload"))}
    u5 = q("""SELECT year(observation_date) yr, value FROM observations WHERE indicator='wdi_sh_dyn_mort'
              AND value IS NOT NULL ORDER BY observation_date DESC LIMIT 1""")
    return {
        "ipc": {"analysis": li["analysis"], "period": cur.get("period"), "source_url": li["source_url"],
                "population_analyzed": cur.get("ipc_population_analyzed"),
                "phase3plus_population": cur.get("ipc_phase3plus_population"),
                "phase3plus_share": cur.get("ipc_phase3plus_share"),
                "phase4_population": cur.get("ipc_phase4_population"),
                "phase5_population": cur.get("ipc_phase5_population"),
                "previous": prev,
                "projections": [{"name": k, **v} for k, v in li["periods"].items() if k != "current"]},
        "states": states, "model": model, "prices": prices, "displacement": displacement, "harvest": harvest,
        "nutrition": nutrition,
        "under5_mortality": records(u5)[0] if len(u5) else None,
        "coverage": ov["coverage"],
    }


# ---------------------------------------------------------------- displacement
@app.get("/api/v1/displacement")
def displacement(geo_id: str | None = None):
    if geo_id:
        df = q("""SELECT month, idps, idp_share, idp_age_months, dtm_operation FROM features_adm2_monthly
                  WHERE geo_id=? AND idps IS NOT NULL ORDER BY month""", [geo_id])
        return {"series": records(df)}
    loc = q("SELECT * FROM art_model_f_displacement ORDER BY idp_share DESC NULLS LAST")
    nat = q("""SELECT observation_date, value, json_extract_string(attributes,'$.operation') operation
               FROM observations WHERE dataset_id='iom_dtm_sdn' AND geographic_level='adm0'
               AND json_extract_string(attributes,'$.reason')='Conflict' ORDER BY 1""")
    nat = nat.groupby(["observation_date", "operation"]).value.sum().reset_index()
    ref = q("""SELECT indicator, observation_date, value FROM observations WHERE dataset_id='hapi_refugees'
               ORDER BY observation_date""")
    return {"localities": records(loc), "national_series": records(nat), "refugees": records(ref),
            "source": "IOM DTM (HDX), UNHCR via HDX HAPI",
            "note": "DTM operations measure different populations; series are shown separately and never summed."}


@app.get("/api/v1/health-access")
def health_access():
    """THARA questions 4 and 5: where health care and humanitarian access may be deteriorating."""
    from thara.models.analytics import ACCESS_SIGNALS
    loc = q("SELECT * FROM art_model_i_access_watch ORDER BY n_flags DESC, n_signals_observed DESC") \
        if table_exists("art_model_i_access_watch") else pd.DataFrame()
    inc = q("""SELECT indicator, observation_date, value FROM observations WHERE dataset_id='insecurity_insight_sdn'
               AND geographic_level='adm0' AND indicator IN ('ii_health_care_attacks','ii_aid_worker_incidents')
               AND observation_date >= '2022-01-01' ORDER BY observation_date""")
    fund = q("""SELECT indicator, year(observation_date) AS year, value FROM observations
                WHERE dataset_id='hapi_funding_sdn' AND year(observation_date) >= 2015 ORDER BY 2""")
    pres = q("""SELECT observation_date AS month,
                       count(*) FILTER (WHERE indicator='partners_all' AND value = 0) AS localities_without_partner,
                       count(*) FILTER (WHERE indicator='partners_health' AND value = 0)
                           AS localities_without_health_partner
                FROM observations WHERE dataset_id='ocha_3w_sdn' GROUP BY 1 ORDER BY 1""")
    mv = q("""SELECT validation_strategy FROM model_versions WHERE model_id='model_i_access_watch'""")
    return {"localities": records(loc), "national_incidents": records(inc), "funding": records(fund),
            "presence": records(pres),
            "signals": [{"key": k, "feature": v[0], "label": v[2]} for k, v in ACCESS_SIGNALS.items()],
            "validation": mv.validation_strategy.iloc[0] if len(mv) else None,
            "data_nature": "derived",
            "source": "OCHA 3W (HDX), Insecurity Insight (HDX), HeiGIT (HDX), OCHA FTS via HDX HAPI",
            "note": "A count of warning signals, not a forecast: there is no outcome series for health or "
                    "humanitarian access to validate a forecast against. Thresholds were fixed in advance."}


# ---------------------------------------------------------------- map layers
LAYERS = {
    "ipc_official": "Official IPC area phase (latest analysis)",
    "ipc_phase3plus": "IPC Phase 3+ share (latest current analysis)",
    "model_risk": "Model B: P(Phase 3+ share ≥ 20%) — model estimate",
    "model_phase4": "Model B: P(Phase 4+ share ≥ 20%) — model estimate",
    "env_stress": "Environmental stress index (latest season month)",
    "rainfall": "Seasonal rainfall, % of normal",
    "prices": "Retail sorghum price, YoY change (state median)",
    "displacement": "IDPs as share of baseline population",
    "crop_vegetation": "Cropland vegetation, main-season FPAR anomaly (z-score, JRC ASAP)",
    "wasting_2018": "Child wasting (WHZ < −2), S3M II 2018 survey — pre-war baseline",
    "verified_incidents": "Documented incidents, verified media — last 12 months (Sudan Shahid)",
    "access_watch": "Health and humanitarian access watch — warning signals (Model I)",
    "hospital_access": "Population within 1 hour's drive of a hospital (pre-war road and facility map)",
    "partners_change": "Change in organisations reporting activity (last 3 months vs 6 before)",
    "population_ratio": "WorldPop ÷ COD-PS population — where the two baselines disagree",
    "lisa_level": "Spatial clusters (LISA) of IPC Phase 3+ share — latest round",
    "lisa_change": "Spatial clusters (LISA) of change in Phase 3+ share — latest round",
    "coverage": "Data coverage status",
}


@app.get("/api/v1/map/layers")
def map_layers():
    return [{"id": k, "label": v} for k, v in LAYERS.items()]


@app.get("/api/v1/map/layer/{layer}")
def map_layer(layer: str):
    if layer not in LAYERS:
        raise HTTPException(404, f"unknown layer; choose from {list(LAYERS)}")
    meta: dict[str, Any] = {"layer": layer, "label": LAYERS[layer]}
    if layer in ("ipc_official", "ipc_phase3plus"):
        ind = "ipc_area_phase_official" if layer == "ipc_official" else "ipc_phase3plus_share"
        df = q(f"""SELECT geographic_id geo_id, geographic_name, geographic_level, value, reporting_period_start,
                          reporting_period_end, confidence_level, data_nature,
                          json_extract_string(attributes,'$.analysis') analysis,
                          json_extract(attributes,'$.component_geo_ids') comps
                   FROM observations WHERE dataset_id='ipc_sdn' AND indicator=?
                   AND json_extract_string(attributes,'$.validity_period')='current'
                   AND geographic_level IN ('adm2','ipc_area')""", [ind])
        df["pub"] = pd.to_datetime(df.analysis, format="%b %Y")
        latest = df[df.pub == df.pub.max()]
        rows = []
        for r in latest.itertuples():
            if r.geo_id:
                rows.append({"geo_id": r.geo_id, "value": r.value, "resolution": "locality", "unit_name": r.geographic_name})
            else:
                comps = json.loads(r.comps) if isinstance(r.comps, str) else []
                for g in comps or []:
                    rows.append({"geo_id": g, "value": r.value, "resolution": "multi-locality IPC area",
                                 "unit_name": r.geographic_name})
        vals = pd.DataFrame(rows).sort_values("value").drop_duplicates("geo_id", keep="last") if rows else pd.DataFrame()
        meta.update(analysis=latest.analysis.iloc[0] if len(latest) else None,
                    period=f"{str(latest.reporting_period_start.min())[:10]} – {str(latest.reporting_period_end.max())[:10]}" if len(latest) else None,
                    data_nature="official_assessment", source="IPC via HDX",
                    note="Where IPC analysed several localities as one area, each component shows the area value "
                         "(resolution: multi-locality IPC area). IDP/refugee population groups are not mapped.")
    elif layer in ("model_risk", "model_phase4"):
        mid = "model_b_bayes_phase3plus" if layer == "model_risk" else "model_b_bayes_phase4plus"
        df = q("""SELECT geographic_id geo_id, json_extract(probabilities,'$.p_share_ge_20pct')::DOUBLE value,
                         point, lower, upper, data_completeness, observation_status, target_period_start
                  FROM model_predictions WHERE model_id=?""", [mid])
        vals = df
        meta.update(data_nature="model_estimate", source=mid, disclaimer=DISCLAIMER,
                    target_period=str(df.target_period_start.iloc[0])[:10] if len(df) else None)
    elif layer == "wasting_2018":
        vals = q("""SELECT geographic_id geo_id, value, json_extract(attributes,'$.ci95_low')::DOUBLE ci95_low,
                           json_extract(attributes,'$.ci95_high')::DOUBLE ci95_high, geographic_name unit_name
                    FROM observations WHERE dataset_id='s3m_ii_sdn_2018' AND indicator='s3m_wasting_whz'
                    AND geographic_level='adm2'""")
        meta.update(data_nature="observed", source="S3M II 2018 (Federal Ministry of Health, UNICEF) via HDX",
                    period="2018", resolution="locality (2018 names matched to current p-codes)",
                    note="Measured in 2018, before the April 2023 war. It shows where wasting was already high, "
                         "not current nutrition status. Localities not surveyed or not matched are grey.")
    elif layer == "access_watch":
        if not table_exists("art_model_i_access_watch"):
            raise HTTPException(503, "Model I not computed yet; run the models stage")
        vals = q("""SELECT geo_id, watch_level value, n_flags, n_signals_observed, flags
                    FROM art_model_i_access_watch""")
        meta.update(data_nature="derived", source="model_i_access_watch", resolution="locality",
                    note="Count of five warning signals: organisations reporting falling ≥ 30%, no health partner "
                         "for 3 months, reported attacks on health care rising in the state, attacks on aid "
                         "workers in the state, and under a quarter of people within an hour of a hospital. "
                         "High = 3 or more, watch = 2. A descriptive flag count, not a forecast.")
    elif layer in ("hospital_access", "partners_change", "population_ratio"):
        col = {"hospital_access": "hospital_access_60min_share", "partners_change": "partners_change_6m",
               "population_ratio": "worldpop_to_codps"}[layer]
        m = q(f"SELECT max(month) m FROM features_adm2_monthly WHERE {col} IS NOT NULL").m[0]
        vals = q(f"SELECT geo_id, {col} value, month FROM features_adm2_monthly WHERE month=?", [m])
        meta.update(month=str(m)[:7], resolution="locality",
                    data_nature={"hospital_access": "derived", "partners_change": "observed",
                                 "population_ratio": "estimate"}[layer],
                    source={"hospital_access": "HeiGIT accessibility indicators (Feb 2026)",
                            "partners_change": "OCHA Sudan 3W (monthly)",
                            "population_ratio": "WorldPop R2025A and COD-PS"}[layer],
                    note={"hospital_access": "Potential access computed from facilities and roads mapped in "
                                             "OpenStreetMap. It does not know which hospitals still work. Grey: "
                                             "locality not covered by HeiGIT.",
                          "partners_change": "Organisations that reported activities in the locality, last 3 "
                                             "months against the 6 months before. Falls when organisations leave "
                                             "or lose access, and also when reports arrive late.",
                          "population_ratio": "Neither baseline reflects displacement since April 2023. Values "
                                              "far from 1 mark localities where per-person rates depend heavily "
                                              "on which baseline is used."}[layer])
    elif layer == "verified_incidents":
        end = q("""SELECT max(reporting_period_start) m FROM observations
                   WHERE dataset_id='sudan_shahid_verified' AND geographic_level='adm2'""").m[0]
        if end is None or pd.isna(end):
            raise HTTPException(503, "Sudan Shahid data not ingested yet; run the ingest and normalize stages")
        start = (pd.Timestamp(end) - pd.DateOffset(months=11)).date()
        vals = q("""SELECT geographic_id geo_id, sum(value) value FROM observations
                    WHERE dataset_id='sudan_shahid_verified' AND geographic_level='adm2'
                    AND reporting_period_start BETWEEN ? AND ? GROUP BY 1""", [start, end])
        meta.update(period=f"{start:%Y-%m} – {pd.Timestamp(end):%Y-%m}", data_nature="observed",
                    source="Sudan Shahid (C4ADS, CIR, Sudan Human Rights Hub); ACLED rows excluded",
                    resolution="locality",
                    note="Incidents seen in photos, videos or satellite images that CIR or a C4ADS partner located "
                         "and checked. The count follows how much footage is found and verified, not how much "
                         "violence there is, and it has fallen sharply since 2024. Grey means no documented "
                         "incident, not no violence.")
    elif layer in ("env_stress", "rainfall", "prices", "displacement", "crop_vegetation"):
        col = {"env_stress": None, "rainfall": "rain_season_pct", "prices": "sorghum_price_yoy",
               "displacement": "idp_share", "crop_vegetation": "fpar_crop_season_z"}[layer]
        if layer == "env_stress":
            m = q("SELECT max(month) m FROM art_model_d_env_stress WHERE env_stress_index IS NOT NULL").m[0]
            vals = q("SELECT geo_id, env_stress_index value, month FROM art_model_d_env_stress WHERE month=?", [m])
        else:
            m = q(f"SELECT max(month) m FROM features_adm2_monthly WHERE {col} IS NOT NULL").m[0]
            vals = q(f"SELECT geo_id, {col} value, month FROM features_adm2_monthly WHERE month=?", [m])
        meta.update(month=str(m)[:10], data_nature="satellite_estimate" if layer == "crop_vegetation" else
                    "observed/derived",
                    resolution="state-level (markets) mapped to localities" if layer == "prices" else "locality")
        if layer == "crop_vegetation":
            meta.update(source="JRC ASAP (MODIS/VIIRS FPAR over the ASAP v04 crop mask)",
                        note="Mean Jul–Oct z-score of vegetation on cropland only, against each unit's own history. "
                             "Grey = no cropland in the mask or no data. Vegetation is not a food-security measure.")
    elif layer in ("lisa_level", "lisa_change"):
        what = "phase3plus_share" if layer == "lisa_level" else "change_vs_previous_round"
        if not table_exists("art_model_c_lisa"):
            raise HTTPException(503, "LISA not computed yet; run the models stage")
        d = q("SELECT * FROM art_model_c_lisa WHERE quantity=? AND round=(SELECT max(round) FROM art_model_c_lisa)", [what])
        vals = d.rename(columns={"value": "input_value"}).rename(columns={"cluster": "value"})[
            ["geo_id", "value", "input_value", "local_i", "p_value", "q_value_fdr", "significant_fdr", "quadrant",
             "n_neighbours"]]
        n_sig = int((d.p_value < 0.05).sum())
        n_fdr = int(d.significant_fdr.fillna(False).sum())
        n_tests = int(d.p_value.notna().sum())
        meta.update(round=str(d["round"].iloc[0]) if len(d) else None, data_nature="derived", source="model_c_spatial",
                    n_tests=n_tests, n_significant_p05=n_sig, n_significant_fdr=n_fdr,
                    note=f"Local Moran's I on {'the official IPC Phase 3+ share' if layer == 'lisa_level' else 'the change in the official IPC Phase 3+ share since the previous round'}"
                         f" (IPC round {d['round'].iloc[0] if len(d) else '—'}). Colour = cluster at permutation p < 0.05: "
                         f"{n_sig} of {n_tests} localities; about {round(0.05 * n_tests)} would be expected by chance. "
                         f"{n_fdr} remain significant after false-discovery-rate correction. "
                         "A cluster is a statistical description of similarity to neighbours, not a classification.")
    else:
        from thara.quality.checks import locality_coverage
        c = locality_coverage()
        vals = c.rename(columns={"observation_status": "value"})[["geo_id", "value", "coverage_score", "missing_domains"]]
        meta.update(data_nature="metadata")
    meta["values"] = records(vals, ("comps",)) if len(vals) else []
    return meta


# ---------------------------------------------------------------- region detail
@app.get("/api/v1/regions/{geo_id}")
def region(geo_id: str):
    u = q("SELECT * EXCLUDE (geometry_geojson) FROM geo_units WHERE geo_id=?", [geo_id])
    if u.empty:
        raise HTTPException(404, "unknown geo_id")
    ipc = q("""SELECT indicator, value, reporting_period_start ps, reporting_period_end pe, data_nature,
                      json_extract_string(attributes,'$.analysis') analysis,
                      json_extract_string(attributes,'$.validity_period') validity, geographic_name, source_url
               FROM observations WHERE dataset_id='ipc_sdn' AND (geographic_id=? OR
                    list_contains(from_json(json_extract(attributes,'$.component_geo_ids'),'["VARCHAR"]'), ?))
               AND indicator IN ('ipc_phase3plus_share','ipc_phase4_share','ipc_phase5_share',
                                 'ipc_area_phase_derived','ipc_area_phase_official','ipc_phase3plus_population')
               ORDER BY ps""", [geo_id, geo_id])
    fews = q("""SELECT reporting_period_start ps, max(value) worst_phase, any_value(data_nature) data_nature
                FROM observations WHERE dataset_id='fewsnet_ipc_sdn' AND geographic_id=? GROUP BY 1 ORDER BY 1""",
             [geo_id])
    preds = q("""SELECT model_id, target, issue_date, target_period_start, point, lower, upper, interval_level,
                        probabilities, contributions, inputs_available, data_completeness, observation_status
                 FROM model_predictions WHERE geographic_id=?""", [geo_id])
    feats = q("""SELECT month, rain_season_pct, ndvi_season_pct, fpar_crop_season_z, cropland_share, cereal_prod_anom,
                        conflict_events_6m, idp_share, sorghum_price_yoy
                 FROM features_adm2_monthly WHERE geo_id=? AND month >= '2019-01-01' ORDER BY month""", [geo_id])
    nutrition = q("""SELECT dataset_id, indicator, value, unit, reporting_period_start ps, data_nature, geographic_name,
                            json_extract(attributes,'$.ci95_low')::DOUBLE ci95_low,
                            json_extract(attributes,'$.ci95_high')::DOUBLE ci95_high
                     FROM observations WHERE dataset_id IN ('s3m_ii_sdn_2018','unicef_gam_caseload_sdn')
                     AND geographic_id=? ORDER BY dataset_id, indicator, ps""", [geo_id])
    incidents = q("""SELECT reporting_period_start AS month, value AS incidents,
                            json_extract(attributes,'$.by_source') AS by_source
                     FROM observations WHERE dataset_id='sudan_shahid_verified' AND geographic_id=?
                     ORDER BY month""", [geo_id])
    access_series = q("""SELECT month, partners_all, partners_health, health_attacks_6m, aid_incidents_6m
                         FROM features_adm2_monthly WHERE geo_id=? AND month >= '2023-01-01'
                         AND (partners_all IS NOT NULL OR health_attacks_6m IS NOT NULL) ORDER BY month""", [geo_id])
    access_static = q("""SELECT any_value(hospital_access_60min_share) hospital_60, any_value(phc_access_60min_share) phc_60,
                                max_by(population_worldpop, month) population_worldpop,
                                max_by(worldpop_to_codps, month) worldpop_to_codps
                         FROM features_adm2_monthly WHERE geo_id=?""", [geo_id])
    watch = q("SELECT * FROM art_model_i_access_watch WHERE geo_id=?", [geo_id]) \
        if table_exists("art_model_i_access_watch") else pd.DataFrame()
    from thara.quality.checks import locality_coverage
    cov = locality_coverage()
    cov = cov[cov.geo_id == geo_id]
    return {"unit": records(u)[0], "ipc_history": records(ipc),
            "fewsnet_worst_subunit_phase": records(fews),
            "forecasts": records(preds, ("probabilities", "contributions", "inputs_available")),
            "indicators": records(feats), "nutrition": records(nutrition),
            "verified_incidents": records(incidents, ("by_source",)),
            "access": {"series": records(access_series), **(records(access_static)[0] if len(access_static) else {}),
                       "watch": records(watch)[0] if len(watch) else None},
            "coverage": records(cov)[0] if len(cov) else None,
            "sources": records(q("SELECT dataset_id, name, original_url, license FROM datasets WHERE dataset_id IN "
                                 "('ipc_sdn','fewsnet_ipc_sdn','wfp_rainfall_sdn','wfp_ndvi_sdn','hapi_conflict_events',"
                                 "'iom_dtm_sdn','wfp_food_prices_sdn','cod_ps_sdn','asap_cropland_sdn',"
                                 "'fewsnet_crop_production_sdn','s3m_ii_sdn_2018','unicef_gam_caseload_sdn',"
                                 "'sudan_shahid_verified','ocha_3w_sdn','insecurity_insight_sdn',"
                                 "'heigit_health_access_sdn','worldpop_sdn')")),
            "disclaimer": DISCLAIMER}


# ---------------------------------------------------------------- models
@app.get("/api/v1/models")
def models():
    return records(q("SELECT * FROM model_versions ORDER BY family, model_id"), ("hyperparameters",))


@app.get("/api/v1/models/{model_id}/evaluation")
def model_eval(model_id: str):
    mv = q("SELECT * FROM model_versions WHERE model_id=?", [model_id])
    if mv.empty:
        raise HTTPException(404, "unknown model")
    ev = q("SELECT * FROM model_evaluations WHERE model_id=? ORDER BY split_strategy, fold, metric", [model_id])
    # pooled metric per (split, segment, metric), weighted by fold size; analysis models may have none
    rows_ = [{"split_strategy": s, "segment": g_, "metric": m, "value": float(np.average(d.value, weights=d.n.fillna(1).clip(lower=1)))}
             for (s, g_, m), d in ev.dropna(subset=["value"]).groupby(["split_strategy", "segment", "metric"])]
    agg = pd.DataFrame(rows_, columns=["split_strategy", "segment", "metric", "value"])
    extra = {}
    for name, tbl in (("calibration", "art_model_a_calibration" if "cls" in model_id else "art_model_b_calibration"),
                      ("coefficients", f"art_{model_id}_coefficients"), ("confusion", "art_model_a_ordinal_confusion"),
                      ("morans_i", "art_model_c_morans_i"), ("lag_correlations", "art_model_d_lag_correlations")):
        relevant = (name == "calibration" and (model_id.startswith("model_b") or "cls" in model_id)) or \
                   (name == "coefficients") or (name == "confusion" and "ordinal" in model_id) or \
                   (name == "morans_i" and model_id == "model_c_spatial") or \
                   (name == "lag_correlations" and model_id == "model_d_env_stress")
        if relevant and table_exists(tbl):
            extra[name] = records(q(f"SELECT * FROM {tbl}"))
    return {"model": records(mv, ("hyperparameters",))[0], "metrics_by_fold": records(ev), "metrics": records(agg),
            **extra}


@app.get("/api/v1/models/comparison/food-security")
def model_comparison():
    return records(q("SELECT * FROM art_model_a_cv_summary ORDER BY split_strategy, mae"))


@app.get("/api/v1/models/comparison/prices")
def price_comparison():
    return records(q("""SELECT model_id, segment, metric, value, n FROM model_evaluations
                        WHERE model_id LIKE 'model_e_%' ORDER BY model_id, metric, value"""))


@app.get("/api/v1/features")
def features():
    return feature_records()


# ---------------------------------------------------------------- data observatory
@app.get("/api/v1/data-sources")
def data_sources():
    src = q("SELECT * FROM data_sources")
    ds = q("SELECT * FROM datasets ORDER BY source_id, dataset_id")
    runs = q("SELECT * FROM ingestion_runs ORDER BY started_at DESC LIMIT 200")
    return {"sources": records(src), "datasets": records(ds, ("geographic_coverage",)), "ingestion_runs": records(runs)}


@app.get("/api/v1/data-sources/{dataset_id}/provenance")
def provenance(dataset_id: str):
    from thara.storage import raw
    snaps = raw.list_snapshots(dataset_id)
    if not snaps:
        raise HTTPException(404, "no snapshots")
    return {"dataset_id": dataset_id, "snapshots": [
        {"stamp": s.stamp, **{k: v for k, v in s.manifest.items() if k != "files"},
         "files": [{k: f.get(k) for k in ("filename", "url", "sha256", "bytes", "resource_last_modified",
                                          "last_modified", "content_type")} for f in s.manifest.get("files", [])]}
        for s in snaps]}


@app.get("/api/v1/data-quality")
def data_quality():
    from thara.quality.checks import dataset_freshness, locality_coverage
    rep = q("SELECT * FROM data_quality_reports ORDER BY status, dataset_id")
    cov = locality_coverage()
    return {"reports": records(rep), "freshness": records(dataset_freshness()),
            "locality_coverage": records(cov.drop(columns=[c for c in cov.columns if c.startswith("ok_")])),
            "coverage_summary": cov.observation_status.value_counts().to_dict(),
            "missingness_by_indicator": records(q("""SELECT dataset_id, indicator, missingness_status, count(*) n
                FROM observations GROUP BY 1,2,3 HAVING missingness_status <> 'observed' ORDER BY n DESC LIMIT 50"""))}


@app.get("/api/v1/audit-log")
def audit(limit: int = Query(100, le=1000)):
    return records(q("SELECT * FROM audit_log WHERE action <> 'pipeline_state' ORDER BY ts DESC LIMIT ?", [limit]))


# ---------------------------------------------------------------- scenarios / optimisation
class ScenarioRequest(BaseModel):
    name: str = "custom scenario"
    description: str = ""
    price_change_pct: float = Field(0, ge=-90, le=500, description="Change in staple price level (%)")
    rainfall_change_pct: float = Field(0, ge=-100, le=200)
    ndvi_change_pct: float = Field(0, ge=-100, le=200)
    displacement_change_pct: float = Field(0, ge=-100, le=1000)
    conflict_change_pct: float = Field(0, ge=-100, le=1000)
    assistance_coverage_pct: float = Field(0, ge=0, le=100, description="ASSUMPTION: share of localities' Phase 3+ "
                                                                         "population reached")
    assistance_effect_pct: float = Field(0, ge=0, le=100, description="ASSUMPTION: share of reached people moved "
                                                                       "out of Phase 3+")
    geo_ids: list[str] | None = None


@app.post("/api/v1/scenarios/simulate")
def simulate(req: ScenarioRequest):
    from thara.models.scenarios import simulate as sim
    shocks = req.model_dump(exclude={"geo_ids"})
    return sim(shocks, req.geo_ids)


@app.get("/api/v1/scenarios")
def scenarios():
    return records(q("SELECT * FROM scenario_definitions ORDER BY created_at DESC LIMIT 50"), ("shocks",))


class OptimizationRequest(BaseModel):
    budget_usd: float = Field(50_000_000, gt=0)
    ration_cost_usd_per_person: float = Field(25.0, gt=0)
    transport_cost_usd_per_person_per_100km: float = Field(1.5, ge=0)
    hubs: list[dict] | None = None
    default_accessible_fraction: float = Field(1.0, ge=0, le=1)
    accessible_fraction_overrides: dict[str, float] = {}
    min_coverage_floor: float = Field(0.0, ge=0, le=1)
    severity_weights: dict[str, float] = {"phase3": 1.0, "phase4": 2.0, "phase5": 4.0}
    objective: Literal["efficiency", "equity"] = "efficiency"
    need_source: Literal["ipc_latest_current", "ipc_latest_projection"] = "ipc_latest_current"


@app.post("/api/v1/optimization/run")
def optimize(req: OptimizationRequest):
    from thara.models.optimization import solve
    a = req.model_dump()
    if not a["hubs"]:
        a.pop("hubs")
    res = solve(a)
    from thara.config import settings
    if not settings.read_only:
        with db.session() as con:
            con.execute("INSERT INTO audit_log VALUES (current_timestamp::VARCHAR,'api','optimization_run','',?)",
                        [json.dumps({k: v for k, v in a.items() if k != "accessible_fraction_overrides"})])
    return json.loads(json.dumps(res, default=_clean))
