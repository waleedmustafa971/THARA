"""MODEL H – Hypothetical scenario simulation (Monte Carlo over the Model B posterior).

A scenario perturbs the forecast-frame covariates (e.g. +10% staple prices, −20%
seasonal rainfall, +30% IDPs, +50% conflict) and re-evaluates the Bayesian
posterior predictive. Baseline and scenario use the SAME random draws (common
random numbers), so differences isolate the shock.

Shocks act only through relationships estimated in Model B. Where an estimated
coefficient is weak, the simulated effect will be small and uncertain — the
simulator does not add effects the data do not support. "Assistance coverage"
has no data in THARA and is therefore an ASSUMPTION-BASED adjustment: a fraction
of Phase 3+ population in covered localities is assumed to move to Phase ≤2;
this is labelled separately and never mixed with estimated effects.

SCENARIOS ARE NOT FORECASTS.
"""
from __future__ import annotations

import json
import uuid

import numpy as np
import pandas as pd

from thara.models import bayes as B
from thara.storage import db, raw


class _NullCon:
    """Stands in for a database connection in read-only deployments: runs are not recorded."""
    def execute(self, *a, **k):
        return self


def _no_write():
    from contextlib import nullcontext
    return nullcontext(_NullCon())

_MODEL_CACHE: dict = {}


def _model_and_frame():
    if "m" not in _MODEL_CACHE:
        with db.session(read_only=True) as con:
            panel = con.execute("SELECT * FROM model_panel").df()
            fc = con.execute("SELECT * FROM forecast_frame").df()
        train = panel[panel.lag_phase3plus_share.notna()].reset_index(drop=True)
        fc = fc[fc.lag_phase3plus_share.notna()].reset_index(drop=True)
        # the published Model B fit (same posterior as the forecasts); refit only if the pipeline has not saved one
        m = B.load_fitted("phase3plus_share") or B.fit_chains(train, "phase3plus_share", n_chains=4)
        _MODEL_CACHE.update(m=m, fc=fc)
    return _MODEL_CACHE["m"], _MODEL_CACHE["fc"]


def apply_shocks(fc: pd.DataFrame, s: dict) -> pd.DataFrame:
    x = fc.copy()
    if s.get("price_change_pct"):
        x["sorghum_price_yoy"] = x.sorghum_price_yoy + np.log1p(s["price_change_pct"] / 100)
    if s.get("rainfall_change_pct"):
        x["rain_season_pct"] = x.rain_season_pct * (1 + s["rainfall_change_pct"] / 100)
        x["drought_persistence"] = np.where((x.rain_season_pct < 80) & x.drought_persistence.notna(),
                                            x.drought_persistence + 1, x.drought_persistence)
    if s.get("ndvi_change_pct"):
        x["ndvi_season_pct"] = x.ndvi_season_pct * (1 + s["ndvi_change_pct"] / 100)
    if s.get("displacement_change_pct"):
        x["idp_share"] = x.idp_share * (1 + s["displacement_change_pct"] / 100)
    if s.get("conflict_change_pct"):
        f = 1 + s["conflict_change_pct"] / 100
        x["conflict_rate_6m"] = x.conflict_rate_6m * f
        x["civilian_targeting_6m"] = x.civilian_targeting_6m * f
    return x


def simulate(shocks: dict, geo_ids: list[str] | None = None, n_draws: int | None = None) -> dict:
    m, fc = _model_and_frame()
    if geo_ids:
        fc = fc[fc.geo_id.isin(geo_ids)].reset_index(drop=True)
    seed = 4242
    base = m.predictive(fc, seed=seed)
    scen = m.predictive(apply_shocks(fc, shocks), seed=seed)
    cov = shocks.get("assistance_coverage_pct", 0) / 100
    eff = shocks.get("assistance_effect_pct", 0) / 100
    if cov and eff:
        scen = scen * (1 - cov * eff)  # assumption-based, not estimated
    pop = fc.population.values.astype(float)  # NaN kept: such localities get no people count and are excluded
    has_pop = ~np.isnan(pop)
    diff = scen - base
    rows = []
    for i, r in fc.iterrows():
        rows.append({"geo_id": r.geo_id, "name": r.name_en, "adm1_id": r.adm1_id,
                     "baseline_share_median": float(np.median(base[:, i])),
                     "scenario_share_median": float(np.median(scen[:, i])),
                     "difference_median": float(np.median(diff[:, i])),
                     "difference_q05": float(np.quantile(diff[:, i], 0.05)),
                     "difference_q95": float(np.quantile(diff[:, i], 0.95)),
                     "p_baseline_ge_20pct": float((base[:, i] >= 0.2).mean()),
                     "p_scenario_ge_20pct": float((scen[:, i] >= 0.2).mean()),
                     "additional_people_phase3plus_median": float(np.median(diff[:, i]) * pop[i]) if has_pop[i] else None})
    res = pd.DataFrame(rows).sort_values("difference_median", ascending=False)
    tot = diff[:, has_pop] @ pop[has_pop]
    sid = uuid.uuid4().hex[:10]
    from thara.config import settings
    with (db.session() if not settings.read_only else _no_write()) as con:
        con.execute("INSERT INTO scenario_definitions VALUES (?,?,?,?,?,?)",
                    [sid, shocks.get("name", "custom"), shocks.get("description", ""), json.dumps(shocks),
                     raw.utc_now_iso(), "hypothetical_scenario"])
        con.execute("INSERT INTO audit_log VALUES (?,?,?,?,?)",
                    [raw.utc_now_iso(), "api", "scenario_simulated", sid, json.dumps(shocks)])
    coef = m.coef_summary().set_index("term")
    used = {"sorghum_price_yoy": "price_change_pct", "rain_season_pct": "rainfall_change_pct",
            "ndvi_season_pct": "ndvi_change_pct", "idp_share": "displacement_change_pct",
            "conflict_rate_6m": "conflict_change_pct"}
    return {
        "scenario_id": sid, "data_nature": "hypothetical_scenario", "shocks": shocks,
        "issue_month": str(fc.issue_month.iloc[0])[:10] if len(fc) else None,
        "target_period_start": str(fc.ps.iloc[0])[:10] if len(fc) else None,
        "n_localities": len(fc), "n_draws": int(base.shape[0]),
        "national_additional_people_phase3plus": {"median": float(np.median(tot)), "q05": float(np.quantile(tot, 0.05)),
                                                  "q95": float(np.quantile(tot, 0.95)),
                                                  "localities_excluded_no_population": fc.geo_id[~has_pop].tolist()},
        "estimated_relationships": [{"term": t, "shock": s, "coef_mean": float(coef.loc[t, "mean"]),
                                     "ci90": [float(coef.loc[t, "q05"]), float(coef.loc[t, "q95"])]}
                                    for t, s in used.items() if t in coef.index],
        "assumption_based_adjustments": ({"assistance_coverage_pct": cov * 100, "assistance_effect_pct": eff * 100,
                                          "note": "Not estimated from data; user assumption."} if cov and eff else None),
        "localities": json.loads(res.round(5).to_json(orient="records")),
        "warning": "Hypothetical scenario — not a forecast or an actual event. Effects propagate only through "
                   "relationships estimated in Model B (with their uncertainty).",
    }
