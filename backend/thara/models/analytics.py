"""MODELS C, D, F – spatial dependence, environmental stress, displacement pressure.

These are analytical models: they quantify relationships and produce indicators,
but do not issue forecasts beyond what validation supports.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from thara.models import evaluation as ev
from thara.models import registry as reg
from thara.storage import db

VERSION = "1.0.0"
# 1.1.0: lag correlations also for cropland-masked (JRC ASAP) and state crop-production variables
MODEL_D_VERSION = "1.1.0"
LAG_VARIABLES = ("rain_3m_pct", "rain_season_pct", "ndvi_pct", "ndvi_season_pct",
                 "fpar_crop_z", "fpar_crop_season_z", "fparc_crop_season_z", "spi3_crop", "cereal_prod_anom")
SEED = 20261204


def _q(sql, params=None):
    with db.session(read_only=True) as con:
        return con.execute(sql, params or []).df()


def adjacency_matrix(ids: list[str]) -> np.ndarray:
    adj = _q("SELECT geo_id, neighbor_id FROM geo_adjacency WHERE level=2")
    idx = {g: i for i, g in enumerate(ids)}
    W = np.zeros((len(ids), len(ids)))
    for a, b in zip(adj.geo_id, adj.neighbor_id):
        if a in idx and b in idx:
            W[idx[a], idx[b]] = 1.0
    return W


# ------------------------------------------------------------------ MODEL C
def model_c_spatial(panel: pd.DataFrame) -> pd.DataFrame:
    """Moran's I of Phase-3+ share, of its change between rounds, and of out-of-sample residuals.

    Change-based Moran's I tests whether deterioration clusters (diffusion), which is the
    relevant question for early warning; level-based I alone can reflect static geography.
    """
    rows = []
    try:
        oofb = _q("SELECT * FROM art_model_b_oof_residuals")
    except Exception:
        oofb = pd.DataFrame(columns=["geo_id", "round", "resid"])
    try:
        oofa = _q("SELECT geo_id, round, y - yhat AS resid FROM art_model_a_oof WHERE model='baseline_persistence'")
    except Exception:
        oofa = pd.DataFrame(columns=["geo_id", "round", "resid"])
    for rnd, g in panel.groupby("round"):
        ids = g.geo_id.tolist()
        W = adjacency_matrix(ids)
        for what, vals in (("phase3plus_share", g.phase3plus_share.values),
                           ("change_vs_previous_round", (g.phase3plus_share - g.lag_phase3plus_share).values)):
            r = ev.morans_i(vals, W, seed=SEED)
            rows.append({"round": rnd, "quantity": what, **r})
        for name, oof in (("residual_persistence", oofa), ("residual_bayes_b", oofb)):
            sub = oof[oof["round"] == rnd]
            if len(sub) > 10:
                W2 = adjacency_matrix(sub.geo_id.tolist())
                rows.append({"round": rnd, "quantity": name, **ev.morans_i(sub.resid.values, W2, seed=SEED)})
    out = pd.DataFrame(rows)
    reg.store_artifact("model_c_morans_i", out)
    reg.store_artifact("model_c_lisa", model_c_lisa(panel))
    reg.register_model(
        "model_c_spatial", VERSION, "Model C – spatial dependence analysis", "spatial_analysis", status="analysis",
        research_grade="experimental", datasets=["ipc_sdn", "cod_ab_sdn"], hyperparameters={"weights": "rook, row-standardised",
        "permutations": 999, "local": "LISA, conditional permutation, Benjamini–Hochberg q-values"}, seed=SEED, training_period=f"{panel['round'].min()} – {panel['round'].max()}",
        n_train=len(panel), target="phase3plus_share and its change", features=["adjacency"],
        validation_strategy="permutation inference", horizon="n/a",
        notes="Spatial lag of previous-round share is tested as a predictor in Models A/B (spatial / "
              "spatial_gradient domains). Adjacency is NOT assumed to imply similar conditions: Moran's I on "
              "changes and residuals tests this empirically per round.")
    return out


def model_c_lisa(panel: pd.DataFrame) -> pd.DataFrame:
    """Local Moran's I per locality for every round: Phase 3+ share level and change since the previous round.

    Clusters describe where values are similar to their neighbours' (High-High: a locality and its
    neighbours are all high/deteriorating). They are descriptive statistics, not classifications.
    """
    out = []
    ids = sorted(panel.geo_id.unique())
    W = adjacency_matrix(ids)
    for rnd, g in panel.groupby("round"):
        g = g.set_index("geo_id").reindex(ids)
        for what, vals in (("phase3plus_share", g.phase3plus_share.values),
                           ("change_vs_previous_round", (g.phase3plus_share - g.lag_phase3plus_share).values)):
            if np.isfinite(vals).sum() < 20:
                continue
            r = ev.local_morans_i(vals, W, permutations=999, seed=SEED)
            r.insert(0, "geo_id", ids)
            r.insert(1, "round", rnd)
            r.insert(2, "quantity", what)
            out.append(r)
    return pd.concat(out, ignore_index=True)


# ------------------------------------------------------------------ MODEL D
MASK = {"fpar_crop_z": "cropland", "fpar_crop_season_z": "cropland", "fparc_crop_season_z": "cropland",
        "spi3_crop": "cropland", "cereal_prod_anom": "state production"}


def model_d_environment(panel: pd.DataFrame, monthly: pd.DataFrame) -> dict:
    """Environmental stress index + lag correlation with subsequent IPC change.

    Stress index (per locality-month, growing season only, higher = more stress):
        ESI = mean( z(−rain_3m_pct), z(−ndvi_pct) ) + 0.25 × drought_persistence
    z-scores use each locality's own 2015–2022 distribution of the same calendar month,
    so arid localities with normally low NDVI are not flagged as stressed.
    """
    m = monthly[["geo_id", "month", "rain_3m_pct", "ndvi_pct", "drought_persistence"]].copy()
    m["moy"] = m.month.dt.month
    base = m[m.month.dt.year <= 2022]
    stats_ = base.groupby(["geo_id", "moy"]).agg(r_mu=("rain_3m_pct", "mean"), r_sd=("rain_3m_pct", "std"),
                                                 n_mu=("ndvi_pct", "mean"), n_sd=("ndvi_pct", "std")).reset_index()
    m = m.merge(stats_, on=["geo_id", "moy"], how="left")
    m["z_rain_deficit"] = -(m.rain_3m_pct - m.r_mu) / m.r_sd.replace(0, np.nan)
    m["z_ndvi_deficit"] = -(m.ndvi_pct - m.n_mu) / m.n_sd.replace(0, np.nan)
    m["env_stress_index"] = m[["z_rain_deficit", "z_ndvi_deficit"]].mean(axis=1, skipna=False) + \
        0.25 * m.drought_persistence  # missing persistence → missing index (never treated as 0)
    m.loc[~m.moy.isin([6, 7, 8, 9, 10, 11]), "env_stress_index"] = np.nan  # agricultural season only
    esi = m[["geo_id", "month", "z_rain_deficit", "z_ndvi_deficit", "env_stress_index"]]
    reg.store_artifact("model_d_env_stress", esi.dropna(subset=["z_rain_deficit", "z_ndvi_deficit"], how="all"))

    # lag correlations: anomaly at (target start − L months) vs change in Phase 3+ share
    p = panel[panel.lag_phase3plus_share.notna()].copy()
    p["delta"] = p.phase3plus_share - p.lag_phase3plus_share
    rng = np.random.default_rng(SEED)
    rows = []
    for var in [v for v in LAG_VARIABLES if v in monthly]:
        for L in (1, 3, 6, 9, 12):
            j = p[["geo_id", "ps", "delta", "phase3plus_share"]].copy()
            j["month"] = j.ps.dt.to_period("M").dt.to_timestamp() - pd.DateOffset(months=L)
            j = j.merge(monthly[["geo_id", "month", var]], on=["geo_id", "month"], how="left").dropna()
            if len(j) < 30:
                continue
            rho, pv = stats.spearmanr(j[var], j.delta)
            boots = []
            for _ in range(500):
                s = j.sample(len(j), replace=True, random_state=int(rng.integers(1e9)))
                boots.append(stats.spearmanr(s[var], s.delta)[0])
            rows.append({"variable": var, "mask": MASK.get(var, "all land"), "lag_months": L,
                         "target": "Δ Phase 3+ share", "spearman_rho": rho,
                         "ci95_low": np.nanquantile(boots, 0.025), "ci95_high": np.nanquantile(boots, 0.975),
                         "p_value": pv, "n": len(j)})
    lag = pd.DataFrame(rows)
    reg.store_artifact("model_d_lag_correlations", lag)
    cmp_ = mask_comparison(p, monthly, rng)
    if len(cmp_):
        reg.store_artifact("model_d_mask_comparison", cmp_)
    reg.register_model(
        "model_d_env_stress", MODEL_D_VERSION, "Model D – environmental & agricultural stress index", "environmental_index",
        status="analysis", research_grade="experimental",
        datasets=["wfp_rainfall_sdn", "wfp_ndvi_sdn", "asap_cropland_sdn", "fewsnet_crop_production_sdn"],
        hyperparameters={"lag_variables": list(LAG_VARIABLES), "baseline_years": "2015-2022", "season_months": "Jun–Nov", "persistence_weight": 0.25},
        seed=SEED, training_period="2015–present", n_train=int(esi.env_stress_index.notna().sum()),
        target="env_stress_index (unitless z-score composite)", features=["rain_3m_pct", "ndvi_pct", "drought_persistence"],
        validation_strategy="lag correlation with subsequent IPC change (bootstrap CI)", horizon="n/a",
        notes="Low NDVI or rainfall is NOT equated with food insecurity; correlations are reported with CIs. "
              "Cropland-masked variables (JRC ASAP) are compared with their all-land WFP counterparts on the rows "
              "where both exist (art_model_d_mask_comparison); the stress index itself still uses the all-land series.")
    return {"n_index": int(esi.env_stress_index.notna().sum()), "lag_correlations": lag, "mask_comparison": cmp_}


MASK_PAIRS = (("ndvi_pct", "fpar_crop_z"), ("ndvi_season_pct", "fpar_crop_season_z"), ("rain_3m_pct", "spi3_crop"))


def mask_comparison(p: pd.DataFrame, monthly: pd.DataFrame, rng, n_boot: int = 500) -> pd.DataFrame:
    """Does masking to cropland strengthen the association with later IPC change? For each (all-land, cropland)
    pair and lag, both Spearman correlations are computed on the SAME locality-rounds, and the difference in
    absolute correlation is bootstrapped (resampling rows). A CI including 0 means no detectable gain."""
    rows = []
    for allv, cropv in MASK_PAIRS:
        if allv not in monthly or cropv not in monthly:
            continue
        for L in (1, 3, 6, 9, 12):
            j = p[["geo_id", "ps", "delta"]].copy()
            j["month"] = j.ps.dt.to_period("M").dt.to_timestamp() - pd.DateOffset(months=L)
            j = j.merge(monthly[["geo_id", "month", allv, cropv]], on=["geo_id", "month"], how="left").dropna()
            if len(j) < 30:
                continue
            r_all = stats.spearmanr(j[allv], j.delta)[0]
            r_crop = stats.spearmanr(j[cropv], j.delta)[0]
            diffs = []
            for _ in range(n_boot):
                s = j.sample(len(j), replace=True, random_state=int(rng.integers(1e9)))
                diffs.append(abs(stats.spearmanr(s[cropv], s.delta)[0]) - abs(stats.spearmanr(s[allv], s.delta)[0]))
            lo, hi = np.nanquantile(diffs, [0.025, 0.975])
            rows.append({"all_land_variable": allv, "cropland_variable": cropv, "lag_months": L, "n": len(j),
                         "rho_all_land": r_all, "rho_cropland": r_crop, "abs_rho_gain": abs(r_crop) - abs(r_all),
                         "gain_ci95_low": lo, "gain_ci95_high": hi,
                         "verdict": "cropland stronger" if lo > 0 else ("all-land stronger" if hi < 0 else
                                                                         "no detectable difference")})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ MODEL F
def model_f_displacement(monthly: pd.DataFrame, panel: pd.DataFrame) -> pd.DataFrame:
    """Displacement pressure indicators per locality (latest month with DTM data).

    pressure = IDPs present / baseline population; growth = 6-month log change;
    composite vulnerability = mean of available percentile ranks of
    (idp_share, conflict_rate_6m, env stress proxy −rain_season_pct, latest IPC Phase 3+ share).
    Aggregated to locality level only — no household or site-level data are used.
    """
    last = monthly.sort_values("month").groupby("geo_id").tail(1)
    latest_ipc = panel.sort_values("ps").groupby("geo_id").tail(1)[["geo_id", "phase3plus_share", "round"]]
    d = last.merge(latest_ipc, on="geo_id", how="left")
    comps = {"idp_share": d.idp_share, "conflict_rate_6m": d.conflict_rate_6m,
             "rain_deficit": -d.rain_season_pct, "ipc_phase3plus": d.phase3plus_share}
    ranks = pd.DataFrame({k: v.rank(pct=True) for k, v in comps.items()})
    d["vulnerability_index"] = ranks.mean(axis=1, skipna=True)
    d["vulnerability_components"] = ranks.notna().sum(axis=1)
    d["receiving_pressure_class"] = pd.cut(d.idp_share, [-np.inf, 0.05, 0.2, 0.5, np.inf],
                                           labels=["low (<5%)", "moderate (5–20%)", "high (20–50%)", "very high (>50%)"])
    out = d[["geo_id", "adm1_id", "name_en", "month", "population", "idps", "idp_share", "idp_age_months",
             "idp_growth_6m", "receiving_pressure_class", "conflict_rate_6m", "rain_season_pct", "phase3plus_share",
             "round", "vulnerability_index", "vulnerability_components"]].rename(columns={"round": "ipc_round"})
    out["receiving_pressure_class"] = out.receiving_pressure_class.astype(str)
    reg.store_artifact("model_f_displacement", out)
    # association with subsequent IPC change
    p = panel.dropna(subset=["idp_share", "lag_phase3plus_share"])
    rho, pv = stats.spearmanr(np.log1p(p.idp_share), p.phase3plus_share - p.lag_phase3plus_share)
    reg.register_model(
        "model_f_displacement", VERSION, "Model F – displacement pressure & vulnerability", "descriptive_index",
        status="analysis", research_grade="experimental", datasets=["iom_dtm_sdn", "cod_ps_sdn", "hapi_conflict_events"],
        hyperparameters={}, seed=SEED, training_period="latest", n_train=len(out),
        target="vulnerability_index (percentile composite)", features=list(comps),
        validation_strategy=f"Spearman(log1p idp_share, Δ Phase3+) = {rho:.3f} (p={pv:.3g}, n={len(p)})",
        horizon="n/a", notes="COD-PS baseline predates 2023 displacement; idp_share > 1 is possible in receiving areas.")
    return out
