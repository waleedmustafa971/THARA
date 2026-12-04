"""MODEL E – staple food price analysis and forecasting.

Series: national median (across markets) of monthly retail prices for staples.
Candidates on log prices: naive (random walk), seasonal naive, ETS (additive trend,
damped), SARIMA(1,1,1)(0,1,1)12. Rolling-origin backtest over the last 24 origins,
horizons 1–6; the model with the lowest mean RMSE on log scale is used only if it
beats the naive random walk. Forecasting is refused when < 48 monthly observations.

Affordability: no household income series exists for Sudan in the ingested data, so
THARA reports a PRICE-BASED PROXY: the cost of a monthly cereal ration (13.5 kg/person,
WFP standard 450 g/day) in SDG and USD (parallel-rate converted by WFP). This is not
an affordability measure.

Selection bias (v1.1): markets in besieged or contested areas stop reporting during the
worst periods, and six new markets joined in 2023–24. The national
median therefore mixes price change with sample change. `fe_index_sdg` is a time-dummy
index with market fixed effects that is unaffected by entry/exit; `selection_bias_analysis`
quantifies reporting gaps, their conflict intensity and the price jump at re-entry.
"""
from __future__ import annotations

import logging
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

from thara.config import settings
from thara.models import registry as reg

log = logging.getLogger(__name__)
VERSION = "1.1.0"
SEED = 20261204
STAPLES = {"Sorghum": "Retail", "Millet": "Retail", "Wheat flour": "Retail"}
MIN_OBS = 48
H = 6
RATION_KG = 13.5


def national_series(mp: pd.DataFrame, commodity: str, pricetype: str, col="price_per_unit") -> pd.Series:
    s = mp[(mp.commodity == commodity) & (mp.pricetype == pricetype)].groupby("month")[col].median()
    s.index = pd.DatetimeIndex(s.index).to_period("M").to_timestamp()
    return s.asfreq("MS")


def _fc(name, y: pd.Series, h: int):
    """Forecast log series y (no gaps) h steps; returns (mean, lower80, upper80)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if name == "naive":
            sd = np.std(np.diff(y.values)) * np.sqrt(np.arange(1, h + 1))
            m = np.repeat(y.values[-1], h)
        elif name == "seasonal_naive":
            m = y.values[-12:][:h] if len(y) >= 12 else np.repeat(y.values[-1], h)
            d = y.values[12:] - y.values[:-12]
            sd = np.repeat(np.std(d), h)
        elif name == "ets_damped":
            fit = ExponentialSmoothing(y.values, trend="add", damped_trend=True).fit()
            m = fit.forecast(h)
            sd = np.std(fit.resid) * np.sqrt(np.arange(1, h + 1))
        elif name == "sarima":
            fit = SARIMAX(y.values, order=(1, 1, 1), seasonal_order=(0, 1, 1, 12)).fit(disp=False)
            f = fit.get_forecast(h)
            m = f.predicted_mean
            sd = np.sqrt(f.var_pred_mean)
        else:
            raise ValueError(name)
    z = 1.2816
    return np.asarray(m), np.asarray(m - z * sd), np.asarray(m + z * sd)


N_SCORE = 24      # origins used to score and select models (unchanged from v1.0)
N_CALIB_MIN = 8   # minimum past out-of-sample errors per horizon before conformal intervals are used
N_CALIB_MAX = 36  # rolling window of past errors (recent volatility matters most)


def backtest(y: pd.Series, models=("naive", "seasonal_naive", "ets_damped", "sarima"), n_origins=48):
    rows = []
    for k in range(n_origins, 0, -1):
        cut = len(y) - k - H + 1
        if cut < 36:
            continue
        tr, te = y.iloc[:cut], y.iloc[cut:cut + H]
        for mname in models:
            try:
                m, lo, up = _fc(mname, tr, len(te))
            except Exception as e:  # numerical failures recorded, not hidden
                log.warning("price backtest %s failed: %s", mname, e)
                continue
            for h, (yy, mm, l, u) in enumerate(zip(te.values, m, lo, up), start=1):
                rows.append({"model": mname, "origin": tr.index[-1], "h": h, "err": mm - yy, "in80": l <= yy <= u,
                             "width80": u - l})
    return pd.DataFrame(rows)


def conformal_quantiles(past_err: np.ndarray, level: float = 0.8):
    """Interval offsets from past out-of-sample errors (err = forecast − actual, log scale):
    actual ∈ [forecast − q_hi, forecast − q_lo]. Returns None when too few errors exist."""
    e = np.asarray(past_err, float)[-N_CALIB_MAX:]
    if len(e) < N_CALIB_MIN:
        return None
    a = (1 - level) / 2
    n = len(e)
    # finite-sample conformal correction: use the ⌈(n+1)(1−a)⌉/n empirical quantile
    hi_q = min(1.0, np.ceil((n + 1) * (1 - a)) / n)
    lo_q = max(0.0, np.floor((n + 1) * a) / n)
    return float(np.quantile(e, lo_q)), float(np.quantile(e, hi_q))


def conformal_backtest(bt: pd.DataFrame) -> pd.DataFrame:
    """Sequential (online) evaluation: the interval for origin o, horizon h uses only errors at horizon h
    from earlier origins whose target month was already observed at o (origin' + h ≤ o)."""
    out = []
    for (mname, h), g in bt.groupby(["model", "h"]):
        g = g.sort_values("origin")
        for r in g.itertuples():
            past = g[(g.origin + pd.DateOffset(months=int(h))) <= r.origin]
            q = conformal_quantiles(past.err.values)
            if q is None:
                continue
            actual_minus_fc = -r.err
            out.append({"model": mname, "origin": r.origin, "h": h, "in80_conformal": -q[1] <= actual_minus_fc <= -q[0],
                        "width80_conformal": q[1] - q[0], "in80": r.in80, "width80": r.width80})
    return pd.DataFrame(out)


def run() -> dict:
    mp = pd.read_parquet(settings.processed_dir / "wfp_food_prices_sdn" / "market_prices.parquet")
    mp["month"] = pd.to_datetime(mp.month)
    out, all_bt, all_fc, ind = {}, [], [], []
    for commodity, pt in STAPLES.items():
        s = national_series(mp, commodity, pt)
        su = national_series(mp, commodity, pt, "usd_per_unit")
        # indicators: inflation, anomaly, ration-cost proxy
        df = pd.DataFrame({"price_sdg": s, "price_usd": su})
        df["yoy_inflation"] = np.exp(np.log(df.price_sdg).diff(12)) - 1
        df["mom_change"] = np.exp(np.log(df.price_sdg).diff(1)) - 1
        lp = np.log(df.price_sdg)
        trend = lp.rolling(12, min_periods=9).mean().shift(1)
        resid = lp - trend
        df["price_anomaly_z"] = (resid - resid.rolling(36, min_periods=24).mean().shift(1)) / \
            resid.rolling(36, min_periods=24).std().shift(1)
        df["usd_yoy_change"] = np.exp(np.log(df.price_usd).diff(12)) - 1
        df["ration_cost_sdg"] = df.price_sdg * RATION_KG
        df["ration_cost_usd"] = df.price_usd * RATION_KG
        df["n_markets"] = mp[(mp.commodity == commodity) & (mp.pricetype == pt)].groupby("month").market_id.nunique()
        fe, _ = matched_index(mp[(mp.commodity == commodity) & (mp.pricetype == pt)])
        df["fe_index_sdg"] = fe.reindex(df.index)        # composition-robust (market fixed effects), from 2019
        df["fe_index_yoy"] = np.exp(np.log(df.fe_index_sdg).diff(12)) - 1
        df["commodity"] = commodity
        ind.append(df.reset_index(names="month"))

        y = np.log(s.dropna())
        y = y[y.index >= y.index[-1] - pd.DateOffset(months=120)]  # last 10 years
        contiguous = y.asfreq("MS")
        gaps = int(contiguous.isna().sum())
        y = contiguous.interpolate(limit=2).dropna()
        if len(y) < MIN_OBS:
            out[commodity] = {"status": "insufficient_history", "n": len(y)}
            continue
        bt_all = backtest(y)
        conf = conformal_backtest(bt_all)
        score_origins = sorted(bt_all.origin.unique())[-N_SCORE:]
        bt = bt_all[bt_all.origin.isin(score_origins)].copy()
        conf = conf[conf.origin.isin(score_origins)]
        bt["commodity"] = commodity
        all_bt.append(bt)
        summ = bt.groupby("model").agg(rmse_log=("err", lambda e: float(np.sqrt(np.mean(e ** 2)))),
                                       mae_log=("err", lambda e: float(np.mean(np.abs(e)))),
                                       coverage80=("in80", "mean"), n=("err", "size"))
        summ["mape_pct"] = bt.groupby("model").err.apply(lambda e: float(np.mean(np.abs(np.expm1(e))) * 100))
        cs = conf.groupby("model").agg(coverage80_conformal=("in80_conformal", "mean"),
                                       width80_conformal=("width80_conformal", "mean"),
                                       coverage80_same_rows=("in80", "mean"), width80_same_rows=("width80", "mean"),
                                       n_conformal=("in80", "size"))
        summ = summ.join(cs)
        best = summ.rmse_log.idxmin()
        chosen = best if summ.loc[best, "rmse_log"] < summ.loc["naive", "rmse_log"] else "naive"
        m, lo, up = _fc(chosen, y, H)
        # conformal intervals for the live forecast: used when they were better calibrated in the sequential backtest
        interval_method = "model"
        c = summ.loc[chosen]
        if pd.notna(c.get("coverage80_conformal")) and \
                abs(c.coverage80_conformal - 0.8) < abs(c.coverage80_same_rows - 0.8):
            qs = [conformal_quantiles(bt_all[(bt_all.model == chosen) & (bt_all.h == h)].sort_values("origin").err.values)
                  for h in range(1, H + 1)]
            if all(q is not None for q in qs):
                lo = m - np.array([q[1] for q in qs])
                up = m - np.array([q[0] for q in qs])
                interval_method = "conformal"
        idx = pd.date_range(y.index[-1] + pd.offsets.MonthBegin(1), periods=H, freq="MS")
        all_fc.append(pd.DataFrame({"commodity": commodity, "month": idx, "model": chosen,
                                    "point_sdg_kg": np.exp(m), "lower80": np.exp(lo), "upper80": np.exp(up),
                                    "interval_method": interval_method,
                                    "last_observed_month": y.index[-1], "data_nature": "model_forecast"}))
        mid = f"model_e_price_{commodity.lower().replace(' ', '_')}"
        reg.register_model(
            mid, VERSION, f"Model E – {commodity} retail price forecast", "time_series", status="primary",
            research_grade="experimental", datasets=["wfp_food_prices_sdn"],
            hyperparameters={"candidates": list(summ.index), "chosen": chosen, "sarima": "(1,1,1)(0,1,1)12",
                             "interval_method": interval_method, "conformal_window": [N_CALIB_MIN, N_CALIB_MAX],
                             "log_transform": True, "interpolated_gaps": gaps}, seed=SEED,
            training_period=f"{y.index[0]:%Y-%m} – {y.index[-1]:%Y-%m}", n_train=len(y),
            target=f"log national median {commodity} retail price (SDG/kg)", features=["own history"],
            validation_strategy="rolling origin, 24 origins, horizons 1–6", horizon="1–6 months",
            notes=f"Chosen only if better than naive random walk. Best by RMSE: {best}.")
        reg.record_evaluations(mid, VERSION, [
            {"split_strategy": "rolling_origin", "fold": "all", "segment": f"model={mn}",
             "metrics": {"rmse_log": r.rmse_log, "mae_log": r.mae_log, "interval_coverage_80": r.coverage80,
                         "mape_pct": r.mape_pct, "n": r.n,
                         "interval_coverage_80_conformal": r.get("coverage80_conformal"),
                         "interval_width_80_conformal": r.get("width80_conformal"),
                         "interval_coverage_80_model_same_rows": r.get("coverage80_same_rows"),
                         "interval_width_80_model_same_rows": r.get("width80_same_rows")}}
            for mn, r in summ.iterrows()])
        out[commodity] = {"chosen": chosen, "best": best, "interval_method": interval_method,
                          "summary": summ.round(4).to_dict()}
    reg.store_artifact("model_e_price_indicators", pd.concat(ind, ignore_index=True))
    out["selection_bias"] = selection_bias_analysis(mp)["summary"]
    if all_bt:
        reg.store_artifact("model_e_backtest", pd.concat(all_bt, ignore_index=True))
    if all_fc:
        reg.store_artifact("model_e_forecasts", pd.concat(all_fc, ignore_index=True))
    return out


# ------------------------------------------------------------------ reporting gaps & selection bias
def matched_index(sub: pd.DataFrame, col: str = "price_per_unit", start: str = "2019-01-01") -> tuple[pd.Series, pd.Series]:
    """Composition-robust national price index from `start` (time-dummy method with market fixed effects):

        log p_mt = α_m + δ_t + e_mt,   index_t = exp(δ_t − δ_0) × (all-market median of the first month)

    δ_t compares each market only with itself, so markets entering or leaving the sample (new markets in
    2023, besieged markets going silent) do not move the index, and it has no chain drift. A month with no
    report gets no δ_t (missing, never interpolated). Returns (index, markets reporting per month)."""
    sub = sub[sub.month >= start]
    p = sub.groupby(["month", "market_id"])[col].median().unstack()
    p = p.reindex(pd.date_range(p.index.min(), p.index.max(), freq="MS"))
    n = p.notna().sum(axis=1)
    lp = np.log(p.where(p > 0))
    obs = lp.stack().reset_index()
    obs.columns = ["month", "market_id", "y"]
    obs = obs[np.isfinite(obs.y)].reset_index(drop=True)  # pandas 3 stack() keeps NaN
    months = [m for m in p.index if n[m] > 0]
    mi = {m: i for i, m in enumerate(months)}
    ki = {k: j for j, k in enumerate(p.columns)}
    T, K = len(months), len(p.columns)
    X = np.zeros((len(obs), T - 1 + K))
    r = np.arange(len(obs))
    t = obs.month.map(mi).values
    X[r[t > 0], t[t > 0] - 1] = 1.0                      # δ_0 = 0 (base month)
    X[r, T - 1 + obs.market_id.map(ki).values] = 1.0
    coef, *_ = np.linalg.lstsq(X, obs.y.values, rcond=None)
    delta = pd.Series(np.nan, index=p.index)
    delta[(n > 0).values] = np.r_[0.0, coef[:T - 1]]
    return np.exp(delta) * p.iloc[0].median(), n


def reporting_gaps(mp: pd.DataFrame, commodity: str, pricetype: str, monthly: pd.DataFrame,
                   since: str = "2021-01-01") -> tuple[pd.DataFrame, dict]:
    """Gap episodes (months without a report between two reports) per market since `since`, with the
    locality's conflict rate during the gap vs. while reporting, and the market's price change across the gap
    in excess of the matched national index (re-entry jump). Positive excess = the market's prices rose more
    than elsewhere while it was silent, i.e. the national median under-stated inflation during the gap."""
    sub = mp[(mp.commodity == commodity) & (mp.pricetype == pricetype)]
    idx, _ = matched_index(sub)
    lidx = np.log(idx)
    conf = monthly.set_index(["geo_id", "month"]).conflict_rate_6m
    rows = []
    for (mid, mname, adm1, adm2), g in sub.groupby(["market_id", "market", "admin1", "adm2_id"]):
        s = g.groupby("month").price_per_unit.median()
        s = s[s.index >= since]
        if len(s) < 2:
            continue
        full = s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="MS"))
        miss = full.isna()
        rep_months = full.index[~miss]
        c_rep = conf.reindex([(adm2, m) for m in rep_months]).mean()
        run = (miss != miss.shift()).cumsum()
        for _, gm in full[miss].groupby(run[miss]):
            start, end = gm.index.min(), gm.index.max()
            before, after = start - pd.offsets.MonthBegin(1), end + pd.offsets.MonthBegin(1)
            excess = (np.log(full[after]) - np.log(full[before])) - (lidx.get(after, np.nan) - lidx.get(before, np.nan))
            rows.append({"commodity": commodity, "market_id": mid, "market": mname, "admin1": adm1, "adm2_id": adm2,
                         "gap_start": start, "gap_end": end, "months": len(gm),
                         "conflict_rate_6m_during_gap": conf.reindex([(adm2, m) for m in gm.index]).mean(),
                         "conflict_rate_6m_when_reporting": c_rep,
                         "reentry_excess_log_change": excess})
        last = full.index.max()
        if last < sub.month.max():  # currently silent: an open gap, no re-entry yet
            months = pd.date_range(last + pd.offsets.MonthBegin(1), sub.month.max(), freq="MS")
            rows.append({"commodity": commodity, "market_id": mid, "market": mname, "admin1": adm1, "adm2_id": adm2,
                         "gap_start": months.min(), "gap_end": None, "months": len(months),
                         "conflict_rate_6m_during_gap": conf.reindex([(adm2, m) for m in months]).mean(),
                         "conflict_rate_6m_when_reporting": c_rep, "reentry_excess_log_change": np.nan})
    gaps = pd.DataFrame(rows)
    summ = {"commodity": commodity, "n_gaps": len(gaps), "n_markets_with_gaps": int(gaps.market_id.nunique()) if len(gaps) else 0,
            "n_open_gaps": int(gaps.gap_end.isna().sum()) if len(gaps) else 0}
    if len(gaps):
        pc = gaps.dropna(subset=["conflict_rate_6m_during_gap", "conflict_rate_6m_when_reporting"])
        d = np.log1p(pc.conflict_rate_6m_during_gap) - np.log1p(pc.conflict_rate_6m_when_reporting)
        ex = gaps.reentry_excess_log_change.dropna()
        rng = np.random.default_rng(SEED)
        bd = [rng.choice(d.values, len(d)).mean() for _ in range(2000)] if len(d) > 2 else [np.nan]
        be = [rng.choice(ex.values, len(ex)).mean() for _ in range(2000)] if len(ex) > 2 else [np.nan]
        summ.update(n_gaps_with_conflict_data=int(len(d)),
                    mean_log_conflict_ratio_gap_vs_reporting=float(d.mean()) if len(d) else None,
                    ci95_conflict=[float(np.nanquantile(bd, 0.025)), float(np.nanquantile(bd, 0.975))],
                    share_gaps_more_conflict_than_when_reporting=float((d > 0).mean()) if len(d) else None,
                    n_closed_gaps=int(len(ex)),
                    mean_reentry_excess_log_change=float(ex.mean()) if len(ex) else None,
                    ci95_reentry=[float(np.nanquantile(be, 0.025)), float(np.nanquantile(be, 0.975))])
    return gaps, summ


def selection_bias_analysis(mp: pd.DataFrame) -> dict:
    """Reporting gaps, re-entry jumps and the composition effect for the staple series (stored as artifacts)."""
    from thara.storage import db
    with db.session(read_only=True) as con:
        monthly = con.execute("SELECT geo_id, month, conflict_rate_6m FROM features_adm2_monthly").df()
    monthly["month"] = pd.to_datetime(monthly.month)
    all_gaps, summaries = [], []
    for commodity, pt in STAPLES.items():
        gaps, summ = reporting_gaps(mp, commodity, pt, monthly)
        sub = mp[(mp.commodity == commodity) & (mp.pricetype == pt)]
        med = national_series(mp, commodity, pt)
        idx, _ = matched_index(sub)
        common = med.index.intersection(idx.index)
        rel = np.log(med[common]) - np.log(idx[common])
        recent = rel[rel.index >= "2023-04-01"].dropna()
        summ.update(composition_effect_log_latest=float(recent.iloc[-1]) if len(recent) else None,
                    composition_effect_log_max_abs_since_2023_04=float(recent.abs().max()) if len(recent) else None,
                    yoy_median_latest=float(np.expm1(np.log(med).diff(12).dropna().iloc[-1])) if med.notna().sum() > 13 else None,
                    yoy_matched_latest=float(np.expm1(np.log(idx).diff(12).dropna().iloc[-1])) if idx.notna().sum() > 13 else None)
        all_gaps.append(gaps)
        summaries.append(summ)
    g = pd.concat(all_gaps, ignore_index=True)
    if len(g):
        reg.store_artifact("model_e_reporting_gaps", g)
    s = pd.DataFrame(summaries)
    for c in ("ci95_conflict", "ci95_reentry"):
        if c in s:
            s[c] = s[c].map(lambda v: None if v is None or (isinstance(v, float) and np.isnan(v)) else str(np.round(v, 4).tolist()))
    reg.store_artifact("model_e_selection_bias", s)
    return {"gaps": len(g), "summary": summaries}
