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
VERSION = "1.0.0"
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


def backtest(y: pd.Series, models=("naive", "seasonal_naive", "ets_damped", "sarima"), n_origins=24):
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
                rows.append({"model": mname, "origin": tr.index[-1], "h": h, "err": mm - yy, "in80": l <= yy <= u})
    return pd.DataFrame(rows)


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
        bt = backtest(y)
        bt["commodity"] = commodity
        all_bt.append(bt)
        summ = bt.groupby("model").agg(rmse_log=("err", lambda e: float(np.sqrt(np.mean(e ** 2)))),
                                       mae_log=("err", lambda e: float(np.mean(np.abs(e)))),
                                       coverage80=("in80", "mean"), n=("err", "size"))
        summ["mape_pct"] = bt.groupby("model").err.apply(lambda e: float(np.mean(np.abs(np.expm1(e))) * 100))
        best = summ.rmse_log.idxmin()
        chosen = best if summ.loc[best, "rmse_log"] < summ.loc["naive", "rmse_log"] else "naive"
        m, lo, up = _fc(chosen, y, H)
        idx = pd.date_range(y.index[-1] + pd.offsets.MonthBegin(1), periods=H, freq="MS")
        all_fc.append(pd.DataFrame({"commodity": commodity, "month": idx, "model": chosen,
                                    "point_sdg_kg": np.exp(m), "lower80": np.exp(lo), "upper80": np.exp(up),
                                    "last_observed_month": y.index[-1], "data_nature": "model_forecast"}))
        mid = f"model_e_price_{commodity.lower().replace(' ', '_')}"
        reg.register_model(
            mid, VERSION, f"Model E – {commodity} retail price forecast", "time_series", status="primary",
            research_grade="experimental", datasets=["wfp_food_prices_sdn"],
            hyperparameters={"candidates": list(summ.index), "chosen": chosen, "sarima": "(1,1,1)(0,1,1)12",
                             "log_transform": True, "interpolated_gaps": gaps}, seed=SEED,
            training_period=f"{y.index[0]:%Y-%m} – {y.index[-1]:%Y-%m}", n_train=len(y),
            target=f"log national median {commodity} retail price (SDG/kg)", features=["own history"],
            validation_strategy="rolling origin, 24 origins, horizons 1–6", horizon="1–6 months",
            notes=f"Chosen only if better than naive random walk. Best by RMSE: {best}.")
        reg.record_evaluations(mid, VERSION, [
            {"split_strategy": "rolling_origin", "fold": "all", "segment": f"model={mn}",
             "metrics": {"rmse_log": r.rmse_log, "mae_log": r.mae_log, "interval_coverage_80": r.coverage80,
                         "mape_pct": r.mape_pct, "n": r.n}} for mn, r in summ.iterrows()])
        out[commodity] = {"chosen": chosen, "best": best, "summary": summ.round(4).to_dict()}
    reg.store_artifact("model_e_price_indicators", pd.concat(ind, ignore_index=True))
    if all_bt:
        reg.store_artifact("model_e_backtest", pd.concat(all_bt, ignore_index=True))
    if all_fc:
        reg.store_artifact("model_e_forecasts", pd.concat(all_fc, ignore_index=True))
    return out
