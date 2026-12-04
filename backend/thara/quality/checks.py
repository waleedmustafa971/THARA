"""Data quality: validation, freshness, coverage and per-locality observation status.

"An absence of reported food insecurity is not evidence of food security":
coverage is measured per domain and per locality, and localities are classified
as well / partially / poorly / not sufficiently observed.
"""
from __future__ import annotations

from datetime import date

import pandas as pd

from thara.normalize.common import record_quality
from thara.registry.sources import DATASETS
from thara.storage import db

# domain → (indicator SQL filter, max acceptable age in months)
DOMAIN_RULES = {
    "ipc": ("dataset_id='ipc_sdn' AND indicator='ipc_phase3plus_share' AND data_nature='official_assessment'", 12),
    "markets": ("dataset_id='wfp_food_prices_sdn' AND indicator='price_sorghum_retail'", 3),
    "rainfall": ("dataset_id='wfp_rainfall_sdn' AND indicator='rainfall_1m_pct_normal'", 2),
    "vegetation": ("dataset_id='wfp_ndvi_sdn' AND indicator='ndvi_pct_normal'", 2),
    "conflict": ("dataset_id='hapi_conflict_events' AND indicator='conflict_events_political_violence'", 2),
    "displacement": ("dataset_id='iom_dtm_sdn' AND indicator='idp_population'", 4),
}


def _months(a: date, b: date) -> int:
    return (b.year - a.year) * 12 + (b.month - a.month)


def locality_coverage(today: date | None = None) -> pd.DataFrame:
    today = today or date.today()
    with db.session(read_only=True) as con:
        units = con.execute("SELECT geo_id, adm1_id, name_en FROM geo_units WHERE level=2").df()
        out = units.copy()
        for dom, (flt, max_age) in DOMAIN_RULES.items():
            if dom == "markets":  # markets observed at market points; assign via adm1 (state-level coverage)
                q = f"""SELECT json_extract_string(attributes,'$.adm1_id') adm1_id, max(observation_date) d
                        FROM observations WHERE {flt} GROUP BY 1"""
                last = con.execute(q).df()
                out = out.merge(last.rename(columns={"d": f"last_{dom}"}), on="adm1_id", how="left")
            elif dom == "ipc":
                q = f"""SELECT geographic_id geo_id, max(observation_date) d FROM observations
                        WHERE {flt} AND geographic_level='adm2' GROUP BY 1"""
                last = con.execute(q).df()
                comp = con.execute(f"""SELECT DISTINCT unnest(from_json(json_extract(attributes,'$.component_geo_ids'),
                        '["VARCHAR"]')) geo_id, observation_date d FROM observations WHERE {flt}
                        AND geographic_level='ipc_area'""").df()
                last = pd.concat([last, comp]).groupby("geo_id").d.max().reset_index()
                out = out.merge(last.rename(columns={"d": f"last_{dom}"}), on="geo_id", how="left")
            else:
                q = f"""SELECT geographic_id geo_id, max(observation_date) d FROM observations
                        WHERE {flt} AND geographic_level='adm2' AND value IS NOT NULL GROUP BY 1"""
                last = con.execute(q).df()
                out = out.merge(last.rename(columns={"d": f"last_{dom}"}), on="geo_id", how="left")
            ages = out[f"last_{dom}"].map(lambda d: _months(pd.Timestamp(d).date(), today) if pd.notna(d) else None)
            out[f"age_{dom}_months"] = ages
            out[f"ok_{dom}"] = ages.map(lambda a: a is not None and not pd.isna(a) and a <= max_age)
    oks = out[[f"ok_{d}" for d in DOMAIN_RULES]]
    out["domains_current"] = oks.sum(axis=1)
    out["coverage_score"] = out.domains_current / len(DOMAIN_RULES)

    def status(r):
        if r.coverage_score >= 5 / 6 and r.ok_ipc:
            return "well_observed"
        if r.coverage_score >= 0.5:
            return "partially_observed"
        if r.coverage_score >= 1 / 3:
            return "poorly_observed"
        return "not_sufficiently_observed"
    out["observation_status"] = out.apply(status, axis=1)
    out["missing_domains"] = oks.apply(lambda r: ", ".join(d for d in DOMAIN_RULES if not r[f"ok_{d}"]), axis=1)
    for c in [c for c in out.columns if c.startswith("last_")]:
        out[c] = out[c].astype(str).replace({"NaT": None, "None": None})
    return out


def dataset_freshness(today: date | None = None) -> pd.DataFrame:
    today = today or date.today()
    with db.session(read_only=True) as con:
        ds = con.execute("SELECT dataset_id, last_retrieved_at, observation_end, update_policy_days, last_status, "
                         "n_observations, enabled, access FROM datasets").df()
    ds["days_since_retrieval"] = ds.last_retrieved_at.map(
        lambda s: (pd.Timestamp.now(tz="UTC") - pd.Timestamp(s)).days if isinstance(s, str) and s else None)
    ds["data_lag_days"] = ds.observation_end.map(lambda d: (pd.Timestamp(today) - pd.Timestamp(d)).days
                                                 if pd.notna(d) else None)
    ds["retrieval_overdue"] = ds.apply(lambda r: bool(r.days_since_retrieval is not None and
                                                      r.days_since_retrieval > r.update_policy_days), axis=1)
    return ds


def run_validation() -> list[dict]:
    """Schema/plausibility checks on the observation table; results go to data_quality_reports."""
    checks = []
    with db.session(read_only=True) as con:
        q = lambda s: con.execute(s).fetchone()[0]  # noqa: E731
        checks.append(("observations", "share_out_of_range", q(
            "SELECT count(*) FROM observations WHERE unit='share (0-1)' AND (value < 0 OR value > 1.0001)")))
        checks.append(("observations", "negative_counts", q(
            "SELECT count(*) FROM observations WHERE unit IN ('persons','count') AND value < 0")))
        checks.append(("observations", "missing_source_url", q("SELECT count(*) FROM observations WHERE source_url IS NULL")))
        checks.append(("observations", "missing_dates", q(
            "SELECT count(*) FROM observations WHERE observation_date IS NULL")))
        checks.append(("observations", "future_observations", q(
            "SELECT count(*) FROM observations WHERE observation_date > current_date AND "
            "data_nature NOT IN ('official_projection','ipc_compatible_projection')")))
        checks.append(("ipc_sdn", "phase_shares_not_summing_to_1", q("""
            WITH s AS (SELECT geographic_name, reporting_period_start, attributes, sum(value) tot FROM observations
                       WHERE dataset_id='ipc_sdn' AND regexp_matches(indicator, '^ipc_phase[1-5]_share$')
                       GROUP BY 1,2,3) SELECT count(*) FROM s WHERE abs(tot-1) > 0.06""")))
        checks.append(("observations", "unmatched_geography", q(
            "SELECT count(*) FROM observations WHERE geo_match_method='unmatched'")))
        checks.append(("observations", "missing_in_source_values", q(
            "SELECT count(*) FROM observations WHERE missingness_status <> 'observed'")))
        total = q("SELECT count(*) FROM observations")
    out = []
    for ds, name, n in checks:
        status = "pass" if n == 0 else ("info" if name in ("unmatched_geography", "missing_in_source_values",
                                                             "phase_shares_not_summing_to_1") else "warning")
        detail = f"{n} of {total} observations" if ds == "observations" else f"{n} unit-periods"
        if name == "phase_shares_not_summing_to_1":
            detail += " (IPC rounds shares to 5%; tolerance ±6pp)"
        record_quality(ds, name, status, detail, n)
        out.append({"dataset_id": ds, "check": name, "status": status, "n": n})
    # registry-level checks
    for spec in DATASETS:
        if spec.access == "credentials" and not spec.enabled:
            record_quality(spec.dataset_id, "credentials_required", "info",
                           "Optional connector; not run without credentials.", 0)
    return out
