"""Feature engineering → analytical layer.

Outputs (DuckDB + data/analytical/*.parquet):
  * features_adm2_monthly – one row per locality × month (2015-01 → latest)
  * ipc_targets           – IPC current-analysis outcomes per locality × round
  * model_panel           – targets joined with issue-month features (lead = 3 months)
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from thara.config import settings
from thara.features.definitions import FEATURE_VERSION
from thara.storage import db

log = logging.getLogger(__name__)
LEAD_MONTHS = 3          # features observed ≥ 3 months before target period start
PANEL_START = "2015-01-01"
SEASON_RAIN = (6, 7, 8, 9, 10)
SEASON_NDVI = (7, 8, 9, 10)


def _q(sql: str, params=None) -> pd.DataFrame:
    with db.session(read_only=True) as con:
        return con.execute(sql, params or []).df()


def _month(s) -> pd.Series:
    return pd.to_datetime(s).dt.to_period("M").dt.to_timestamp()


def adm2_units() -> pd.DataFrame:
    return _q("SELECT geo_id, adm1_id, name_en, population FROM geo_units WHERE level = 2")


ASAP_FEATURES = {"asap_fpar_z_crop": "fpar_crop_z", "asap_fparc_z_crop_season": "fparc_crop_season_z",
                 "asap_fpar_z_rangeland": "fpar_range_z", "asap_spi3_crop": "spi3_crop"}
PRODUCTION_AVAILABLE_MONTH = 4   # state production for agricultural year Y is usable from April of Y+1
PRODUCTION_MAX_AGE_MONTHS = 18


def cropland_features(units: pd.DataFrame, months: pd.DatetimeIndex) -> pd.DataFrame:
    """Cropland-masked vegetation and rainfall (JRC ASAP) per locality-month, plus the static cropland share.
    Empty columns when the ASAP dataset has not been ingested."""
    cols = list(ASAP_FEATURES.values()) + ["fpar_crop_season_z", "cropland_share"]
    full = pd.date_range(months[0] - pd.DateOffset(months=12), months[-1], freq="MS")
    grid = pd.MultiIndex.from_product([units.geo_id, full], names=["geo_id", "month"]).to_frame(index=False)
    a = _q("""SELECT geographic_id geo_id, observation_date AS month, indicator, value FROM observations
              WHERE dataset_id='asap_cropland_sdn' AND geographic_level='adm2' AND value IS NOT NULL""")
    if a.empty:
        return grid.assign(**{c: np.nan for c in cols})[["geo_id", "month"] + cols]
    static = a[a.indicator == "cropland_share"].groupby("geo_id").value.first().rename("cropland_share")
    a = a[a.indicator.isin(ASAP_FEATURES)]
    a["month"] = _month(a.month)
    w = a.pivot_table(index=["geo_id", "month"], columns="indicator", values="value").reset_index()
    w = w.rename(columns=ASAP_FEATURES)
    g = grid.merge(w, on=["geo_id", "month"], how="left").sort_values(["geo_id", "month"])
    for c in ASAP_FEATURES.values():
        if c not in g:
            g[c] = np.nan
    # main-season (Jul–Oct) mean of the cropland FPAR anomaly, carried through the dry season like ndvi_season_pct
    g["season_year"] = np.where(g.month.dt.month >= SEASON_RAIN[0], g.month.dt.year, g.month.dt.year - 1)
    g["_f"] = g.fpar_crop_z.where(g.month.dt.month.isin(SEASON_NDVI))
    g["_fn"] = g._f.notna().astype(int)
    gs = g.groupby(["geo_id", "season_year"])
    fs, fn = gs._f.cumsum(), gs._fn.cumsum()
    g["fpar_crop_season_z"] = np.where(fn >= 2, fs / fn.replace(0, np.nan), np.nan)
    g["fpar_crop_season_z"] = g.groupby("geo_id").fpar_crop_season_z.transform(lambda x: x.ffill(limit=8))
    # season-cumulative FPAR is defined only inside the growing cycle: keep the latest in-season value ≤ 8 months
    g["fparc_crop_season_z"] = g.groupby("geo_id").fparc_crop_season_z.transform(lambda x: x.ffill(limit=8))
    g["cropland_share"] = g.geo_id.map(static)
    return g[["geo_id", "month"] + cols]


def cereal_production_feature(units: pd.DataFrame, months: pd.DatetimeIndex) -> pd.DataFrame:
    """State sorghum + millet production anomaly (log ratio to the previous five years), attached to each
    locality of the state from April after the harvest (publication lag) for at most 18 months."""
    cols = ["cereal_prod_anom", "cereal_prod_year"]
    grid = pd.MultiIndex.from_product([units.geo_id, months], names=["geo_id", "month"]).to_frame(index=False)
    grid = grid.merge(units[["geo_id", "adm1_id"]], on="geo_id")
    path = settings.processed_dir / "fewsnet_crop_production_sdn" / "state_staple_production.parquet"
    if not path.exists():
        return grid.assign(cereal_prod_anom=np.nan, cereal_prod_year=np.nan)[["geo_id", "month"] + cols]
    p = pd.read_parquet(path).dropna(subset=["log_anomaly"])
    p["avail"] = pd.to_datetime((p.ag_year + 1).astype(int).astype(str) + f"-{PRODUCTION_AVAILABLE_MONTH:02d}-01")
    p = p.rename(columns={"geo_id": "adm1_id", "log_anomaly": "cereal_prod_anom", "ag_year": "cereal_prod_year"})
    out = pd.merge_asof(grid.sort_values("month"), p[["adm1_id", "avail", "cereal_prod_anom", "cereal_prod_year"]]
                        .sort_values("avail"), left_on="month", right_on="avail", by="adm1_id", direction="backward",
                        tolerance=pd.Timedelta(days=31 * PRODUCTION_MAX_AGE_MONTHS))
    return out[["geo_id", "month"] + cols]


II_FEATURES = {"ii_health_care_attacks": "health_attacks", "ii_aid_worker_incidents": "aid_incidents",
               "ii_water_system_incidents": "water_incidents", "ii_food_system_incidents": "food_system_incidents"}
PARTNER_FEATURES = {"partners_all": "partners_all", "partners_health": "partners_health",
                    "partners_wash": "partners_wash", "partners_nutrition": "partners_nutrition",
                    "partners_food_security": "partners_food_security"}
HEALTH_ACCESS_COLS = (["health_attacks_6m", "health_attacks_change_6m", "aid_incidents_6m", "water_incidents_6m",
                       "food_system_incidents_6m"] + list(PARTNER_FEATURES.values())
                      + ["partners_change_6m", "partners_health_change_6m", "hospital_access_60min_share",
                         "phc_access_60min_share", "population_worldpop", "worldpop_to_codps"])


def _state_incident_features(units: pd.DataFrame, months: pd.DatetimeIndex) -> pd.DataFrame:
    """Insecurity Insight incidents per state-month → 6-month sums broadcast to the state's localities.
    Inside each indicator's coverage window a state-month without a report counts as 0 reported incidents
    (the database records incidents, not reporting periods); outside it the feature is missing."""
    full = pd.date_range(months[0] - pd.DateOffset(months=12), months[-1], freq="MS")
    states = units.adm1_id.dropna().unique()
    grid = pd.MultiIndex.from_product([states, full], names=["adm1_id", "month"]).to_frame(index=False)
    d = _q("""SELECT geographic_id adm1_id, observation_date AS month, indicator, value FROM observations
              WHERE dataset_id='insecurity_insight_sdn' AND geographic_level='adm1'""")
    nat = _q("""SELECT indicator, min(observation_date) a, max(observation_date) b FROM observations
                WHERE dataset_id='insecurity_insight_sdn' AND geographic_level='adm0' GROUP BY 1""")
    out = grid.copy()
    for src, name in II_FEATURES.items():
        w = nat[nat.indicator == src]
        if w.empty:
            out[f"{name}_6m"] = np.nan
            continue
        a, b = _month(w.a).iloc[0], _month(w.b).iloc[0]
        x = d[d.indicator == src].assign(month=lambda t: _month(t.month))
        g = grid.merge(x[["adm1_id", "month", "value"]], on=["adm1_id", "month"], how="left")
        inside = (g.month >= a) & (g.month <= b)
        g["value"] = g.value.where(g.value.notna() | ~inside, 0.0)
        g = g.sort_values(["adm1_id", "month"])
        r6 = g.groupby("adm1_id").value.transform(lambda v: v.rolling(6, min_periods=6).sum())
        out = out.merge(g.assign(**{f"{name}_6m": r6})[["adm1_id", "month", f"{name}_6m"]], on=["adm1_id", "month"])
        if name == "health_attacks":
            prev = out.sort_values(["adm1_id", "month"]).groupby("adm1_id")["health_attacks_6m"].shift(6)
            out["health_attacks_change_6m"] = np.log1p(out.health_attacks_6m) - np.log1p(prev)
    return out[out.month.isin(months)]


def health_access_features(units: pd.DataFrame, months: pd.DatetimeIndex) -> pd.DataFrame:
    """Health-access and humanitarian-access signals per locality-month (empty when not ingested)."""
    grid = pd.MultiIndex.from_product([units.geo_id, months], names=["geo_id", "month"]).to_frame(index=False)
    grid = grid.merge(units[["geo_id", "adm1_id", "population"]], on="geo_id", how="left")
    grid = grid.merge(_state_incident_features(units, months), on=["adm1_id", "month"], how="left")
    # organisations reporting in the 3W (zeros stored by the normaliser for covered months)
    p = _q("""SELECT geographic_id geo_id, observation_date AS month, indicator, value FROM observations
              WHERE dataset_id='ocha_3w_sdn' AND geographic_level='adm2'""")
    if len(p):
        p["month"] = _month(p.month)
        w = p.pivot_table(index=["geo_id", "month"], columns="indicator", values="value").reset_index()
        grid = grid.merge(w.rename(columns=PARTNER_FEATURES), on=["geo_id", "month"], how="left")
    for c in PARTNER_FEATURES.values():
        if c not in grid:
            grid[c] = np.nan
    grid = grid.sort_values(["geo_id", "month"])
    gg = grid.groupby("geo_id")
    for c, out in (("partners_all", "partners_change_6m"), ("partners_health", "partners_health_change_6m")):
        recent = gg[c].transform(lambda v: v.rolling(3, min_periods=3).mean())
        before = gg[c].transform(lambda v: v.shift(3).rolling(6, min_periods=6).mean())
        grid[out] = np.log1p(recent) - np.log1p(before)
    # static potential access (HeiGIT) and the WorldPop baseline for the month's year
    a = _q("""SELECT geographic_id geo_id, indicator, value FROM observations
              WHERE dataset_id='heigit_health_access_sdn' AND geographic_level='adm2'
              AND indicator IN ('hospital_access_60min_share','phc_access_60min_share')""")
    a = a.pivot_table(index="geo_id", columns="indicator", values="value").reset_index() if len(a) else \
        pd.DataFrame(columns=["geo_id"])
    grid = grid.merge(a, on="geo_id", how="left")
    wp = _q("""SELECT geographic_id geo_id, year(observation_date) yr, value population_worldpop FROM observations
               WHERE dataset_id='worldpop_sdn' AND geographic_level='adm2'""")
    grid["yr"] = grid.month.dt.year
    grid = grid.merge(wp, on=["geo_id", "yr"], how="left") if len(wp) else grid.assign(population_worldpop=np.nan)
    grid["worldpop_to_codps"] = grid.population_worldpop / grid.population
    for c in HEALTH_ACCESS_COLS:
        if c not in grid:
            grid[c] = np.nan
    return grid[["geo_id", "month"] + HEALTH_ACCESS_COLS]


def build_monthly() -> pd.DataFrame:
    units = adm2_units()
    last = _q("SELECT max(observation_date) d FROM observations WHERE dataset_id IN "
              "('wfp_rainfall_sdn','hapi_conflict_events','wfp_food_prices_sdn')").d.iloc[0]
    months = pd.date_range(PANEL_START, pd.Timestamp(last).to_period("M").to_timestamp(), freq="MS")
    grid = pd.MultiIndex.from_product([units.geo_id, months], names=["geo_id", "month"]).to_frame(index=False)
    grid = grid.merge(units, on="geo_id", how="left")

    # ---- environment
    env = _q("""SELECT geographic_id geo_id, observation_date AS month, indicator, value FROM observations
                WHERE dataset_id IN ('wfp_rainfall_sdn','wfp_ndvi_sdn') AND geographic_level='adm2'
                AND indicator IN ('rainfall_1m_mm','rainfall_1m_lta_mm','rainfall_1m_pct_normal',
                                  'rainfall_3m_pct_normal','ndvi_pct_normal') AND observation_date >= ?""",
             [pd.Timestamp(PANEL_START) - pd.DateOffset(months=12)])
    env["month"] = _month(env.month)
    env = env.pivot_table(index=["geo_id", "month"], columns="indicator", values="value").reset_index()
    env = env.rename(columns={"rainfall_1m_pct_normal": "rain_1m_pct", "rainfall_3m_pct_normal": "rain_3m_pct",
                              "ndvi_pct_normal": "ndvi_pct", "rainfall_1m_mm": "rain_mm",
                              "rainfall_1m_lta_mm": "rain_lta_mm"})
    full_months = pd.date_range(pd.Timestamp(PANEL_START) - pd.DateOffset(months=12), months[-1], freq="MS")
    eg = pd.MultiIndex.from_product([units.geo_id, full_months], names=["geo_id", "month"]).to_frame(index=False)
    env = eg.merge(env, on=["geo_id", "month"], how="left").sort_values(["geo_id", "month"])
    g = env.groupby("geo_id")
    s6 = g.rain_mm.transform(lambda x: x.rolling(6, min_periods=6).sum())
    l6 = g.rain_lta_mm.transform(lambda x: x.rolling(6, min_periods=6).sum())
    env["rain_6m_pct"] = 100 * s6 / l6.replace(0, np.nan)
    env["season_year"] = np.where(env.month.dt.month >= SEASON_RAIN[0], env.month.dt.year, env.month.dt.year - 1)
    in_season = env.month.dt.month.isin(SEASON_RAIN)
    env["_rs"] = env.rain_mm.where(in_season)
    env["_rl"] = env.rain_lta_mm.where(in_season)
    env["_rn"] = env.rain_mm.where(in_season).notna().astype(int)
    gs = env.groupby(["geo_id", "season_year"])
    cs, cl, cn = gs._rs.cumsum(), gs._rl.cumsum(), gs._rn.cumsum()
    env["rain_season_pct"] = np.where(cn >= 3, 100 * cs / cl.replace(0, np.nan), np.nan)
    # carry the latest season value through the dry season (still "most recent season")
    env["rain_season_pct"] = env.groupby("geo_id").rain_season_pct.transform(lambda x: x.ffill(limit=8))
    env["_nd"] = env.ndvi_pct.where(env.month.dt.month.isin(SEASON_NDVI))
    env["_ndn"] = env._nd.notna().astype(int)
    gs = env.groupby(["geo_id", "season_year"])
    nsum, ncnt = gs._nd.cumsum(), gs._ndn.cumsum()
    env["ndvi_season_pct"] = np.where(ncnt >= 2, nsum / ncnt.replace(0, np.nan), np.nan)
    env["ndvi_season_pct"] = env.groupby("geo_id").ndvi_season_pct.transform(lambda x: x.ffill(limit=8))
    # drought persistence (season months only, run length of <80% months)
    def _persist(df):
        run, out = 0, []
        seen = False
        for m, v in zip(df.month.dt.month, df.rain_1m_pct):
            if m in SEASON_RAIN:
                if pd.isna(v):
                    pass
                else:
                    seen = True
                    run = run + 1 if v < 80 else 0
                if m == SEASON_RAIN[0] and not pd.isna(v):
                    run = 1 if v < 80 else 0
            out.append(run if seen else np.nan)
        return pd.Series(out, index=df.index)
    env["drought_persistence"] = env.groupby("geo_id", group_keys=False)[["month", "rain_1m_pct"]].apply(_persist)
    env = env[["geo_id", "month", "rain_1m_pct", "rain_3m_pct", "rain_6m_pct", "rain_season_pct",
               "drought_persistence", "ndvi_pct", "ndvi_season_pct"]]
    grid = grid.merge(env, on=["geo_id", "month"], how="left")
    grid = grid.merge(cropland_features(units, months), on=["geo_id", "month"], how="left")
    grid = grid.merge(cereal_production_feature(units, months), on=["geo_id", "month"], how="left")

    # ---- conflict (zero-fill only inside ACLED coverage)
    cf = _q("""SELECT geographic_id geo_id, observation_date AS month, indicator, value FROM observations
               WHERE dataset_id='hapi_conflict_events' AND geographic_level='adm2'""")
    cf["month"] = _month(cf.month)
    cov_start, cov_end = cf.month.min(), cf.month.max()
    cf = cf.pivot_table(index=["geo_id", "month"], columns="indicator", values="value", aggfunc="sum").reset_index()
    grid = grid.merge(cf, on=["geo_id", "month"], how="left")
    in_cov = grid.month.between(cov_start, cov_end)
    ccols = [c for c in grid.columns if c.startswith("conflict_")]
    for c in ccols:
        grid.loc[in_cov, c] = grid.loc[in_cov, c].fillna(0)
    grid = grid.sort_values(["geo_id", "month"])
    gg = grid.groupby("geo_id")
    pv_e, pv_f = "conflict_events_political_violence", "conflict_fatalities_political_violence"
    ct_e = "conflict_events_civilian_targeting"
    grid["conflict_events_3m"] = gg[pv_e].transform(lambda x: x.rolling(3, min_periods=3).sum())
    grid["conflict_events_6m"] = gg[pv_e].transform(lambda x: x.rolling(6, min_periods=6).sum())
    grid["conflict_fatalities_6m"] = gg[pv_f].transform(lambda x: x.rolling(6, min_periods=6).sum())
    grid["civilian_targeting_6m"] = gg[ct_e].transform(lambda x: x.rolling(6, min_periods=6).sum())
    grid["conflict_rate_6m"] = grid.conflict_events_6m / grid.population * 1e5
    grid = grid.drop(columns=ccols)

    # ---- displacement (primary DTM series, adm2)
    ser = pd.read_parquet(settings.processed_dir / "iom_dtm_sdn" / "idp_series.parquet")
    ser = ser[(ser.adminLevel == 2) & ser.geographic_id.notna() & ser.idps.notna()].copy()
    ser["month"] = _month(ser.date)
    ser = (ser.sort_values(["geographic_id", "month", "operation_rank", "date"])
              .drop_duplicates(["geographic_id", "month"], keep="first"))
    # keep the primary operation per month: lowest rank available nationally that month
    nat_rank = ser.groupby("month").operation_rank.min().rename("nat_rank")
    ser = ser.merge(nat_rank, on="month")
    ser = ser[ser.operation_rank == ser.nat_rank]
    idp = ser[["geographic_id", "month", "idps", "operation"]].rename(columns={"geographic_id": "geo_id"})
    grid = grid.merge(idp.rename(columns={"idps": "_idp_obs", "operation": "dtm_operation"}),
                      on=["geo_id", "month"], how="left")
    grid["_idp_month"] = grid.month.where(grid._idp_obs.notna())
    gg = grid.groupby("geo_id")
    grid["_idp_ff"] = gg._idp_obs.transform(lambda x: x.ffill(limit=6))
    grid["_idp_m_ff"] = gg._idp_month.transform(lambda x: x.ffill(limit=6))
    grid["idp_share"] = grid._idp_ff / grid.population
    grid["idp_age_months"] = ((grid.month.dt.year - grid._idp_m_ff.dt.year) * 12 +
                              (grid.month.dt.month - grid._idp_m_ff.dt.month))
    near = gg._idp_obs.transform(lambda x: x.ffill(limit=2))
    grid["idp_growth_6m"] = np.log1p(near) - np.log1p(gg._idp_obs.transform(lambda x: x.ffill(limit=2)).shift(6))
    grid.loc[grid.geo_id != grid.geo_id.shift(6), "idp_growth_6m"] = np.nan
    grid["idps"] = grid._idp_ff
    grid = grid.drop(columns=["_idp_obs", "_idp_month", "_idp_ff", "_idp_m_ff"])

    # ---- prices (state median retail sorghum)
    mp = pd.read_parquet(settings.processed_dir / "wfp_food_prices_sdn" / "market_prices.parquet")
    srg = mp[(mp.commodity == "Sorghum") & (mp.pricetype == "Retail") & mp.adm1_id.notna()]
    st = srg.groupby(["adm1_id", "month"]).agg(p=("price_per_unit", "median"), pu=("usd_per_unit", "median"),
                                               n_markets=("market_id", "nunique")).reset_index()
    sm = pd.date_range(st.month.min(), months[-1], freq="MS")
    st = (pd.MultiIndex.from_product([st.adm1_id.unique(), sm], names=["adm1_id", "month"]).to_frame(index=False)
          .merge(st, on=["adm1_id", "month"], how="left").sort_values(["adm1_id", "month"]))
    gs = st.groupby("adm1_id")
    st["sorghum_price_yoy"] = np.log(st.p) - np.log(gs.p.shift(12))
    st["sorghum_price_3m"] = np.log(st.p) - np.log(gs.p.shift(3))
    st["sorghum_price_usd_yoy"] = np.log(st.pu) - np.log(gs.pu.shift(12))
    st = st.rename(columns={"p": "sorghum_price_sdg_kg", "pu": "sorghum_price_usd_kg", "n_markets": "price_n_markets"})
    grid = grid.merge(st, on=["adm1_id", "month"], how="left")
    grid = grid.merge(health_access_features(units, months), on=["geo_id", "month"], how="left")
    grid["log_population"] = np.log(grid.population)
    grid["feature_version"] = FEATURE_VERSION
    return grid


def build_ipc_targets() -> pd.DataFrame:
    """IPC outcomes per locality and analysis/period, aggregated by summing populations
    when several published areas map to one locality."""
    o = _q("""SELECT geographic_id geo_id, indicator, value, reporting_period_start ps, reporting_period_end pe,
                     data_nature, json_extract_string(attributes,'$.analysis') analysis,
                     json_extract_string(attributes,'$.validity_period') validity
              FROM observations WHERE dataset_id='ipc_sdn' AND geographic_level='adm2'
              AND indicator IN ('ipc_population_analyzed','ipc_phase1_population','ipc_phase2_population',
                                'ipc_phase3_population','ipc_phase4_population','ipc_phase5_population')""")
    w = o.pivot_table(index=["geo_id", "ps", "pe", "analysis", "validity", "data_nature"], columns="indicator",
                      values="value", aggfunc="sum").reset_index()
    w.columns.name = None
    pops = [f"ipc_phase{p}_population" for p in range(1, 6)]
    w = w.dropna(subset=pops + ["ipc_population_analyzed"])
    tot = w[pops].sum(axis=1).replace(0, np.nan)
    w = w[tot.notna()].copy()  # zero classified population = not analysed, never a 0 % outcome
    tot = tot[tot.notna()]
    for p in range(1, 6):
        w[f"share{p}"] = w[f"ipc_phase{p}_population"] / tot
    w["phase3plus_share"] = w[["share3", "share4", "share5"]].sum(axis=1, min_count=3)
    w["phase4plus_share"] = w[["share4", "share5"]].sum(axis=1, min_count=2)
    cum = w[["share5"]].values[:, 0]
    phase = np.ones(len(w), dtype=int)
    c = np.zeros(len(w))
    for p in (5, 4, 3, 2):
        c = c + w[f"share{p}"].values
        phase = np.where((phase == 1) & (c >= 0.2 - 1e-9), p, phase)
    w["area_phase"] = phase
    w["ps"] = pd.to_datetime(w.ps)
    w["pe"] = pd.to_datetime(w.pe)
    return w.rename(columns={"ipc_population_analyzed": "pop_analyzed"})


def _months_between(a, b):
    return (b.dt.year - a.dt.year) * 12 + (b.dt.month - a.dt.month)


def build_model_panel(monthly: pd.DataFrame, targets: pd.DataFrame, lead: int = LEAD_MONTHS) -> pd.DataFrame:
    cur = targets[targets.validity == "current"].copy()
    cur["issue_month"] = cur.ps.dt.to_period("M").dt.to_timestamp() - pd.DateOffset(months=lead)
    feats = monthly.rename(columns={"month": "issue_month"})
    panel = cur.merge(feats, on=["geo_id", "issue_month"], how="left")
    # lagged IPC: most recent CURRENT analysis that started strictly before the issue month
    prev = cur[["geo_id", "ps", "phase3plus_share", "phase4plus_share", "area_phase"]].rename(
        columns={"ps": "lag_ps", "phase3plus_share": "lag_phase3plus_share",
                 "phase4plus_share": "lag_phase4plus_share", "area_phase": "lag_area_phase"})
    panel = panel.sort_values("issue_month")
    prev = prev.sort_values("lag_ps")
    panel = pd.merge_asof(panel, prev, left_on="issue_month", right_on="lag_ps", by="geo_id",
                          allow_exact_matches=False, direction="backward")
    panel["months_since_lag_ipc"] = _months_between(panel.lag_ps, panel.ps)
    # neighbours' lagged share
    adj = _q("SELECT geo_id, neighbor_id, shared_border_km w FROM geo_adjacency WHERE level=2")
    lagtab = panel[["geo_id", "ps", "lag_phase3plus_share"]]
    nb = adj.merge(lagtab.rename(columns={"geo_id": "neighbor_id", "lag_phase3plus_share": "nb"}), on="neighbor_id")
    nb = nb.merge(lagtab[["geo_id", "ps"]], on=["geo_id", "ps"])
    nb = nb.dropna(subset=["nb"])
    nbm = nb.groupby(["geo_id", "ps"]).apply(lambda d: np.average(d.nb, weights=d.w), include_groups=False)
    panel = panel.merge(nbm.rename("neighbor_lag_phase3plus").reset_index(), on=["geo_id", "ps"], how="left")
    panel["neighbor_gap_phase3plus"] = panel.neighbor_lag_phase3plus - panel.lag_phase3plus_share
    # IPC projection benchmark covering target start, published before issue month
    proj = targets[targets.validity != "current"].copy()
    proj["pub"] = pd.to_datetime(proj.analysis, format="%b %Y")
    pj = panel[["geo_id", "ps", "issue_month"]].merge(proj[["geo_id", "ps", "pe", "pub", "phase3plus_share",
                                                            "validity"]].rename(columns={"ps": "pps", "pe": "ppe"}),
                                                      on="geo_id")
    pj = pj[(pj.pps <= pj.ps) & (pj.ppe >= pj.ps) & (pj.pub <= pj.issue_month)]
    pj = pj.sort_values("pub").drop_duplicates(["geo_id", "ps"], keep="last")
    panel = panel.merge(pj[["geo_id", "ps", "phase3plus_share", "validity"]].rename(
        columns={"phase3plus_share": "ipc_projection_phase3plus", "validity": "ipc_projection_type"}),
        on=["geo_id", "ps"], how="left")
    panel["month_of_year"] = panel.ps.dt.month
    panel["lean_season"] = panel.month_of_year.isin([5, 6, 7, 8, 9]).astype(int)
    panel["round"] = panel.ps.dt.strftime("%Y-%m")
    return panel.sort_values(["ps", "geo_id"]).reset_index(drop=True)


def build_forecast_frame(monthly: pd.DataFrame, targets: pd.DataFrame, lead: int = LEAD_MONTHS) -> pd.DataFrame:
    """Feature rows for an out-of-sample forecast issued at the latest month with data."""
    issue = monthly.month.max()
    target_start = issue + pd.DateOffset(months=lead)
    rows = monthly[monthly.month == issue].rename(columns={"month": "issue_month"}).copy()
    rows["ps"] = target_start
    cur = targets[targets.validity == "current"]
    last = cur.sort_values("ps").groupby("geo_id").tail(1)
    rows = rows.merge(last[["geo_id", "ps", "phase3plus_share", "phase4plus_share", "area_phase"]].rename(
        columns={"ps": "lag_ps", "phase3plus_share": "lag_phase3plus_share",
                 "phase4plus_share": "lag_phase4plus_share", "area_phase": "lag_area_phase"}), on="geo_id", how="left")
    rows["months_since_lag_ipc"] = _months_between(rows.lag_ps, rows.ps)
    adj = _q("SELECT geo_id, neighbor_id, shared_border_km w FROM geo_adjacency WHERE level=2")
    nb = adj.merge(rows[["geo_id", "lag_phase3plus_share"]].rename(
        columns={"geo_id": "neighbor_id", "lag_phase3plus_share": "nb"}), on="neighbor_id").dropna(subset=["nb"])
    nbm = nb.groupby("geo_id").apply(lambda d: np.average(d.nb, weights=d.w), include_groups=False)
    rows = rows.merge(nbm.rename("neighbor_lag_phase3plus").reset_index(), on="geo_id", how="left")
    rows["neighbor_gap_phase3plus"] = rows.neighbor_lag_phase3plus - rows.lag_phase3plus_share
    proj = targets[targets.validity != "current"]
    pj = proj[(proj.ps <= target_start) & (proj.pe >= target_start)].copy()
    pj["pub"] = pd.to_datetime(pj.analysis, format="%b %Y")
    pj = pj.sort_values("pub").drop_duplicates("geo_id", keep="last")
    rows = rows.merge(pj[["geo_id", "phase3plus_share", "validity"]].rename(
        columns={"phase3plus_share": "ipc_projection_phase3plus", "validity": "ipc_projection_type"}),
        on="geo_id", how="left")
    rows["month_of_year"] = rows.ps.dt.month
    rows["lean_season"] = rows.month_of_year.isin([5, 6, 7, 8, 9]).astype(int)
    return rows


PUBLICATION_LAG_FFILL = 2  # months a feature value may be carried forward (source publication lag)
DYNAMIC_FEATURES = ["rain_1m_pct", "rain_3m_pct", "rain_6m_pct", "rain_season_pct", "drought_persistence", "ndvi_pct",
                    "ndvi_season_pct", "conflict_events_3m", "conflict_events_6m", "conflict_fatalities_6m",
                    "civilian_targeting_6m", "conflict_rate_6m", "sorghum_price_yoy", "sorghum_price_3m",
                    "sorghum_price_usd_yoy", "sorghum_price_sdg_kg", "sorghum_price_usd_kg",
                    "fpar_crop_z", "fpar_crop_season_z", "fparc_crop_season_z", "fpar_range_z", "spi3_crop",
                    "health_attacks_6m", "health_attacks_change_6m", "aid_incidents_6m", "water_incidents_6m",
                    "food_system_incidents_6m", "partners_all", "partners_health", "partners_wash",
                    "partners_nutrition", "partners_food_security", "partners_change_6m",
                    "partners_health_change_6m"]


def apply_publication_lag(monthly: pd.DataFrame) -> pd.DataFrame:
    """Carry each dynamic feature forward ≤ PUBLICATION_LAG_FFILL months so that a forecast issued in
    month t uses the latest *published* value. Applied identically to training and forecasting."""
    m = monthly.sort_values(["geo_id", "month"]).copy()
    g = m.groupby("geo_id")
    for c in DYNAMIC_FEATURES:
        if c in m:
            m[c] = g[c].transform(lambda x: x.ffill(limit=PUBLICATION_LAG_FFILL))
    return m


def run_features() -> dict:
    monthly = build_monthly()
    targets = build_ipc_targets()
    lagged = apply_publication_lag(monthly)
    panel = build_model_panel(lagged, targets)
    fc = build_forecast_frame(lagged, targets)
    out = settings.analytical_dir
    out.mkdir(parents=True, exist_ok=True)
    tables = {"features_adm2_monthly": monthly, "ipc_targets": targets, "model_panel": panel,
              "forecast_frame": fc}
    with db.session() as con:
        for name, df in tables.items():
            df.to_parquet(out / f"{name}.parquet", index=False)
            con.register("_t", df)
            con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM _t")
            con.unregister("_t")
    log.info("features: monthly=%d targets=%d panel=%d forecast=%d", len(monthly), len(targets), len(panel), len(fc))
    return {k: len(v) for k, v in tables.items()}
