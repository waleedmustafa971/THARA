"""MODEL A – Acute food-insecurity forecasting (locality level, 3-month lead).

Targets (from IPC CURRENT analyses, not projections):
  * phase3plus_share – share of analysed population in IPC Phase 3+ (regression)
  * elevated         – derived area phase ≥ 3 (20% rule) (classification)
  * area_phase       – derived area phase 1–5 (ordinal)

Candidates are compared against baselines (persistence, state climatology, and
IPC's own projection where one exists). Validation: rolling origin by IPC round
and leave-one-state-out. Intervals: temporal split-conformal.

THESE ARE MODEL ESTIMATES, NOT IPC CLASSIFICATIONS.
"""
from __future__ import annotations

import logging
import warnings

import lightgbm as lgb
import numpy as np
import pandas as pd
from scipy.special import expit, logit
from sklearn.linear_model import LogisticRegression, Ridge
from statsmodels.miscmodels.ordinal_model import OrderedModel

from thara.models import evaluation as ev
from thara.models import registry as reg
from thara.models.design import Design, completeness, observation_status

log = logging.getLogger(__name__)
SEED = 20261204
VERSION = "1.0.0"
ALL_DOMAINS = ["ipc_history", "spatial", "environment", "conflict", "displacement", "markets"]
INTERVAL = 0.8
EPS = 0.005
DATASETS = ["ipc_sdn", "wfp_rainfall_sdn", "wfp_ndvi_sdn", "hapi_conflict_events", "iom_dtm_sdn",
            "wfp_food_prices_sdn", "cod_ps_sdn", "cod_ab_sdn"]


def _lgb_params():
    return dict(n_estimators=300, learning_rate=0.03, num_leaves=7, min_child_samples=20, subsample=0.8,
                subsample_freq=1, colsample_bytree=0.8, reg_lambda=1.0, random_state=SEED, verbose=-1)


# ------------------------------------------------------------ model wrappers
class Persistence:
    name = "baseline_persistence"

    def fit(self, tr):
        return self

    def predict(self, te):
        return te["lag_phase3plus_share"].values


class StateClimatology:
    name = "baseline_state_climatology"

    def fit(self, tr):
        self.m = tr.groupby("adm1_id").phase3plus_share.mean()
        self.g = tr.phase3plus_share.mean()
        return self

    def predict(self, te):
        return te["adm1_id"].map(self.m).fillna(self.g).values


class RidgeLogit:
    def __init__(self, domains, alpha=3.0, name="ridge_logit"):
        self.domains, self.alpha, self.name = domains, alpha, name

    def fit(self, tr):
        self.d = Design(self.domains).fit(tr)
        X = self.d.transform(tr)
        y = logit(tr.phase3plus_share.clip(EPS, 1 - EPS))
        self.m = Ridge(alpha=self.alpha).fit(X, y)
        return self

    def predict(self, te):
        return expit(self.m.predict(self.d.transform(te)))

    def contributions(self, te):
        X = self.d.transform(te)
        return X * self.m.coef_


class GBM:
    def __init__(self, domains, name="lightgbm"):
        self.domains, self.name = domains, name

    def fit(self, tr):
        self.d = Design(self.domains).fit(tr)
        self.m = lgb.LGBMRegressor(**_lgb_params()).fit(self.d.transform(tr), tr.phase3plus_share)
        return self

    def predict(self, te):
        return np.clip(self.m.predict(self.d.transform(te)), 0, 1)

    def contributions(self, te):
        X = self.d.transform(te)
        c = self.m.predict(X, pred_contrib=True)
        return pd.DataFrame(c[:, :-1], columns=X.columns, index=te.index)


def conformal_halfwidth(model_factory, tr: pd.DataFrame, level=INTERVAL) -> float:
    """Temporal split-conformal: fit on all-but-last training round, score the last round."""
    rounds = sorted(tr["round"].unique())
    if len(rounds) < 3:
        return np.nan
    inner_tr, inner_te = tr[tr["round"].isin(rounds[:-1])], tr[tr["round"] == rounds[-1]]
    m = model_factory().fit(inner_tr)
    r = np.abs(inner_te.phase3plus_share.values - m.predict(inner_te))
    n = len(r)
    q = min(1.0, np.ceil((n + 1) * level) / n)
    return float(np.quantile(r, q))


def candidate_factories():
    return {
        "baseline_persistence": lambda: Persistence(),
        "baseline_state_climatology": lambda: StateClimatology(),
        "ridge_logit_ipc_only": lambda: RidgeLogit(["ipc_history"], name="ridge_logit_ipc_only"),
        "ridge_logit_full": lambda: RidgeLogit(ALL_DOMAINS, name="ridge_logit_full"),
        "ridge_logit_no_spatial": lambda: RidgeLogit([d for d in ALL_DOMAINS if d != "spatial"],
                                                     name="ridge_logit_no_spatial"),
        "lightgbm_full": lambda: GBM(ALL_DOMAINS, name="lightgbm_full"),
        # does reported violence against health care and aid workers add signal? (THARA question 4)
        "ridge_logit_plus_health": lambda: RidgeLogit(ALL_DOMAINS + ["health_access"], name="ridge_logit_plus_health"),
        "lightgbm_plus_health": lambda: GBM(ALL_DOMAINS + ["health_access"], name="lightgbm_plus_health"),
    }


# ----------------------------------------------------------------- evaluation
def evaluate_regression(panel: pd.DataFrame):
    p = panel[panel.lag_phase3plus_share.notna()].reset_index(drop=True)
    facs = candidate_factories()
    folds, oof = [], []
    for split_name, splitter in (("rolling_origin", ev.rolling_origin_splits(p["round"], 2)),
                                 ("leave_one_state_out", ev.leave_group_out_splits(p["adm1_id"]))):
        for fold, trm, tem in splitter:
            tr, te = p[trm], p[tem]
            if len(te) == 0 or len(tr) < 50:
                continue
            for name, fac in facs.items():
                m = fac().fit(tr)
                yhat = m.predict(te)
                hw = conformal_halfwidth(fac, tr) if split_name == "rolling_origin" else np.nan
                lo, up = np.clip(yhat - hw, 0, 1), np.clip(yhat + hw, 0, 1)
                met = ev.regression_metrics(te.phase3plus_share, yhat, lo if not np.isnan(hw) else None,
                                            up if not np.isnan(hw) else None)
                cls = ev.classification_metrics((te.phase3plus_share >= 0.2 - 1e-9).astype(int),
                                                np.clip((yhat - 0.2) / 0.1 + 0.5, 0, 1))
                folds.append({"model": name, "split_strategy": split_name, "fold": fold,
                              "metrics": met | {f"cls_{k}": v for k, v in cls.items() if k in
                                                ("recall", "precision", "false_negative_rate")}})
                if split_name == "rolling_origin":
                    oof.append(pd.DataFrame({"model": name, "fold": fold, "geo_id": te.geo_id.values,
                                             "adm1_id": te.adm1_id.values, "round": te["round"].values,
                                             "y": te.phase3plus_share.values, "yhat": yhat, "lower": lo,
                                             "upper": up, "lag": te.lag_phase3plus_share.values,
                                             "ipc_projection": te.ipc_projection_phase3plus.values}))
    oof = pd.concat(oof, ignore_index=True)
    # IPC projection benchmark (only where IPC published a projection covering the target period)
    bench = oof[(oof.model == "baseline_persistence") & oof.ipc_projection.notna()]
    if len(bench):
        for fold, g in bench.groupby("fold"):
            folds.append({"model": "benchmark_ipc_projection", "split_strategy": "rolling_origin", "fold": fold,
                          "metrics": ev.regression_metrics(g.y, g.ipc_projection)})
            sub = oof[(oof.fold == fold) & oof.ipc_projection.notna()]
            for name, gg in sub.groupby("model"):
                folds.append({"model": name, "split_strategy": "rolling_origin_ipc_projection_subset", "fold": fold,
                              "metrics": ev.regression_metrics(gg.y, gg.yhat)})
    return folds, oof


def summarize(folds) -> pd.DataFrame:
    rows = []
    for f in folds:
        rows.append({"model": f["model"], "split_strategy": f["split_strategy"], "fold": f["fold"], **f["metrics"]})
    df = pd.DataFrame(rows)
    out = []
    metrics = ["mae", "rmse", "bias", "interval_coverage", "interval_width", "cls_recall", "cls_precision",
               "cls_false_negative_rate"]
    for (model, split), g in df.groupby(["model", "split_strategy"]):
        rec = {"model": model, "split_strategy": split, "n": int(g.n.sum()), "folds": len(g)}
        for c in metrics:
            if c in g and g[c].notna().any():
                ok = g[c].notna()
                rec[c] = float(np.average(g.loc[ok, c], weights=g.loc[ok, "n"]))  # n-weighted across folds
        out.append(rec)
    return pd.DataFrame(out)


def evaluate_classification(panel: pd.DataFrame):
    """Elevated (derived area phase ≥ 3) – logistic & LightGBM vs persistence."""
    p = panel[panel.lag_phase3plus_share.notna()].reset_index(drop=True)
    p["elevated"] = (p.area_phase >= 3).astype(int)
    rows, calib = [], []
    for fold, trm, tem in ev.rolling_origin_splits(p["round"], 2):
        tr, te = p[trm], p[tem]
        d = Design(ALL_DOMAINS).fit(tr)
        Xtr, Xte = d.transform(tr), d.transform(te)
        preds = {
            "baseline_persistence": (te.lag_area_phase >= 3).astype(float).values * 0.9 + 0.05,
            "logistic_full": LogisticRegression(C=0.5, max_iter=2000).fit(Xtr, tr.elevated).predict_proba(Xte)[:, 1],
            "lightgbm_classifier": lgb.LGBMClassifier(**_lgb_params()).fit(Xtr, tr.elevated).predict_proba(Xte)[:, 1],
        }
        for name, pr in preds.items():
            rows.append({"model": name, "split_strategy": "rolling_origin", "fold": fold,
                         "metrics": ev.classification_metrics(te.elevated, pr)})
            c = ev.calibration_table(te.elevated, pr)
            c["model"], c["fold"] = name, fold
            calib.append(c)
    return rows, pd.concat(calib, ignore_index=True)


def evaluate_ordinal(panel: pd.DataFrame):
    p = panel[panel.lag_phase3plus_share.notna()].reset_index(drop=True)
    rows, conf = [], []
    cols = ["lag_area_phase", "lag_phase3plus_share", "neighbor_lag_phase3plus"]
    for fold, trm, tem in ev.rolling_origin_splits(p["round"], 2):
        tr, te = p[trm], p[tem]
        d = Design(["ipc_history", "spatial", "conflict", "environment"]).fit(tr)
        Xtr, Xte = d.transform(tr), d.transform(te)
        Xtr = Xtr.loc[:, Xtr.std() > 0]
        Xte = Xte[Xtr.columns]
        classes = sorted(tr.area_phase.unique())
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = OrderedModel(tr.area_phase.astype(int), Xtr, distr="logit").fit(method="bfgs", disp=False,
                                                                                   maxiter=500)
        pr = np.asarray(res.predict(Xte))
        full = np.zeros((len(te), 5))
        for j, c in enumerate(classes):
            full[:, c - 1] = pr[:, j]
        rows.append({"model": "ordinal_logit", "split_strategy": "rolling_origin", "fold": fold,
                     "metrics": ev.ordinal_metrics(te.area_phase.values, full)})
        pers = np.zeros((len(te), 5))
        pers[np.arange(len(te)), te.lag_area_phase.astype(int).values - 1] = 1.0
        rows.append({"model": "baseline_persistence", "split_strategy": "rolling_origin", "fold": fold,
                     "metrics": ev.ordinal_metrics(te.area_phase.values, pers)})
        cm = ev.confusion(te.area_phase.values, np.argmax(full, 1) + 1).stack().rename("n").reset_index()
        cm["fold"] = fold
        conf.append(cm)
    return rows, pd.concat(conf, ignore_index=True)


# --------------------------------------------------------------------- train
def run(panel: pd.DataFrame, forecast: pd.DataFrame) -> dict:
    np.random.seed(SEED)
    folds, oof = evaluate_regression(panel)
    summary = summarize(folds)
    reg.store_artifact("model_a_cv_summary", summary)
    reg.store_artifact("model_a_oof", oof)

    ro = summary[summary.split_strategy == "rolling_origin"].set_index("model")
    base_mae = ro.loc["baseline_persistence", "mae"]
    candidates = ro.drop(index=[i for i in ro.index if i.startswith("baseline") or i.startswith("benchmark")])
    best = candidates.mae.idxmin()
    improves = bool(candidates.loc[best, "mae"] < base_mae)
    primary = best if improves else "baseline_persistence"
    log.info("Model A: best=%s mae=%.4f persistence=%.4f → primary=%s", best, candidates.loc[best, "mae"],
             base_mae, primary)

    # per-candidate registry entries
    trainable = panel[panel.lag_phase3plus_share.notna()]
    facs = candidate_factories()
    for name in facs:
        mrows = [f for f in folds if f["model"] == name]
        doms = getattr(facs[name](), "domains", None)
        reg.register_model(
            f"model_a_{name}", VERSION, f"Model A – {name.replace('_', ' ')}", "food_security_forecast",
            status="primary" if name == primary else ("baseline" if name.startswith("baseline") else "candidate"),
            research_grade="experimental",
            datasets=DATASETS + (["insecurity_insight_sdn"] if doms and "health_access" in doms else []),
            hyperparameters=_lgb_params() if "lightgbm" in name else ({"alpha": 3.0} if "ridge" in name else {}),
            seed=SEED, training_period=f"{trainable['round'].min()} – {trainable['round'].max()}",
            n_train=len(trainable), target="phase3plus_share (IPC current analysis, locality)",
            features=[c for c, _ in Design(doms).raw_columns()] if doms else ["lag_phase3plus_share"],
            validation_strategy="rolling origin by IPC round (≥2 training rounds); "
            "leave-one-state-out", horizon="3 months lead before target period start",
            notes="Selection: primary = lowest rolling-origin MAE among candidates only if it beats persistence.")
        reg.record_evaluations(f"model_a_{name}", VERSION, mrows)
    bench = [f for f in folds if f["model"] == "benchmark_ipc_projection"]
    if bench:
        reg.register_model("benchmark_ipc_projection", VERSION, "Benchmark – IPC official projection",
                           "benchmark", status="benchmark", research_grade="reference", datasets=["ipc_sdn"],
                           hyperparameters={}, seed=0, training_period="n/a", n_train=0,
                           target="phase3plus_share", features=["IPC projection"], validation_strategy="same folds",
                           horizon="as published", notes="IPC projections compared against subsequent IPC current "
                           "analyses where a projection covering the target period existed before the issue month.")
        reg.record_evaluations("benchmark_ipc_projection", VERSION, bench)

    cls_rows, calib = evaluate_classification(panel)
    reg.store_artifact("model_a_calibration", calib)
    for name in ("logistic_full", "lightgbm_classifier", "baseline_persistence"):
        mid = f"model_a_cls_{name}"
        reg.register_model(mid, VERSION, f"Model A – elevated (phase≥3) {name.replace('_', ' ')}",
                           "food_security_classification", status="candidate" if "baseline" not in name else "baseline",
                           research_grade="experimental", datasets=DATASETS, hyperparameters={}, seed=SEED,
                           training_period=f"{trainable['round'].min()} – {trainable['round'].max()}",
                           n_train=len(trainable), target="derived area phase ≥ 3",
                           features=[c for c, _ in Design(ALL_DOMAINS).raw_columns()],
                           validation_strategy="rolling origin", horizon="3 months")
        reg.record_evaluations(mid, VERSION, [r for r in cls_rows if r["model"] == name])
    ord_rows, conf = evaluate_ordinal(panel)
    reg.store_artifact("model_a_ordinal_confusion", conf)
    reg.register_model("model_a_ordinal_logit", VERSION, "Model A – ordinal logit over IPC phases",
                       "food_security_ordinal", status="candidate", research_grade="experimental", datasets=DATASETS,
                       hyperparameters={"distr": "logit"}, seed=SEED,
                       training_period=f"{trainable['round'].min()} – {trainable['round'].max()}",
                       n_train=len(trainable), target="derived area phase (1–5, ordinal)",
                       features=["ipc_history", "spatial", "conflict", "environment"],
                       validation_strategy="rolling origin", horizon="3 months")
    reg.record_evaluations("model_a_ordinal_logit", VERSION, [r for r in ord_rows if r["model"] == "ordinal_logit"])
    reg.record_evaluations("model_a_ordinal_baseline_persistence", VERSION,
                           [r for r in ord_rows if r["model"] == "baseline_persistence"])

    # ---- final fit on all data → forecast
    fac = facs[primary]
    final = fac().fit(trainable)
    hw = conformal_halfwidth(fac, trainable)
    fc = forecast[forecast.lag_phase3plus_share.notna()].copy()
    yhat = final.predict(fc)
    d = Design(ALL_DOMAINS)
    avail = d.availability(fc)
    comp = completeness(avail)
    contrib = None
    if hasattr(final, "contributions"):
        c = final.contributions(fc)
        contrib = [dict(sorted(((k, round(float(v), 4)) for k, v in row.items()), key=lambda kv: -abs(kv[1]))[:6])
                   for _, row in c.iterrows()]
    preds = pd.DataFrame({
        "geographic_id": fc.geo_id.values, "geographic_level": "adm2", "target": "phase3plus_share",
        "issue_date": fc.issue_month.dt.date.values, "target_period_start": fc.ps.dt.date.values,
        "target_period_end": (fc.ps + pd.offsets.MonthEnd(0)).dt.date.values, "horizon_months": 3,
        "point": yhat, "lower": np.clip(yhat - hw, 0, 1), "upper": np.clip(yhat + hw, 0, 1),
        "interval_level": INTERVAL, "contributions": contrib if contrib else [None] * len(fc),
        "inputs_available": avail, "data_completeness": comp,
        "observation_status": [observation_status(c) for c in comp], "data_nature": "model_estimate"})
    reg.record_predictions(f"model_a_{primary}", VERSION, preds)

    # ---- classification & ordinal forecasts, only for models that beat persistence in validation
    cls = pd.DataFrame([{"model": r["model"], **r["metrics"]} for r in cls_rows]).groupby("model").brier.mean()
    best_cls = cls.drop("baseline_persistence").idxmin()
    cls_ok = bool(cls[best_cls] < cls["baseline_persistence"])
    t2 = trainable.assign(elevated=(trainable.area_phase >= 3).astype(int))
    dd = Design(ALL_DOMAINS).fit(t2)
    Xtr, Xfc = dd.transform(t2), dd.transform(fc)
    if cls_ok:
        mdl = (LogisticRegression(C=0.5, max_iter=2000) if best_cls == "logistic_full"
               else lgb.LGBMClassifier(**_lgb_params())).fit(Xtr, t2.elevated)
        pe = mdl.predict_proba(Xfc)[:, 1]
        cp = preds.copy()
        cp["target"], cp["point"], cp["lower"], cp["upper"], cp["interval_level"] = "p_elevated", pe, None, None, None
        if best_cls == "logistic_full":
            cp["contributions"] = [dict(sorted(((k, round(float(v), 4)) for k, v in (row * mdl.coef_[0]).items()),
                                               key=lambda kv: -abs(kv[1]))[:6]) for _, row in Xfc.iterrows()]
        cp["probabilities"] = [{"p_area_phase_ge3": float(x)} for x in pe]
        reg.record_predictions(f"model_a_cls_{best_cls}", VERSION, cp)
        with __import__("thara.storage.db", fromlist=["session"]).session() as con:
            con.execute("UPDATE model_versions SET status='primary' WHERE model_id=?", [f"model_a_cls_{best_cls}"])
    ordm = pd.DataFrame([{"model": r["model"], **r["metrics"]} for r in ord_rows]).groupby("model").rps.mean()
    ord_ok = bool(ordm["ordinal_logit"] < ordm["baseline_persistence"])
    if ord_ok:
        do = Design(["ipc_history", "spatial", "conflict", "environment"]).fit(trainable)
        Xo = do.transform(trainable)
        Xo = Xo.loc[:, Xo.std() > 0]
        classes = sorted(trainable.area_phase.unique())
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            res = OrderedModel(trainable.area_phase.astype(int), Xo, distr="logit").fit(method="bfgs", disp=False,
                                                                                         maxiter=500)
        pr = np.asarray(res.predict(do.transform(fc)[Xo.columns]))
        full = np.zeros((len(fc), 5))
        for j, c in enumerate(classes):
            full[:, c - 1] = pr[:, j]
        op = preds.copy()
        op["target"], op["point"] = "area_phase_expected", full @ np.arange(1, 6)
        op["lower"], op["upper"], op["interval_level"] = None, None, None
        op["probabilities"] = [{f"phase{k + 1}": round(float(v), 4) for k, v in enumerate(row)} for row in full]
        op["contributions"] = None
        reg.record_predictions("model_a_ordinal_logit", VERSION, op)
        with __import__("thara.storage.db", fromlist=["session"]).session() as con:
            con.execute("UPDATE model_versions SET status='primary' WHERE model_id='model_a_ordinal_logit'")
    return {"primary": primary, "best_candidate": best, "improves_on_persistence": improves,
            "summary": summary, "n_forecasts": len(preds), "conformal_halfwidth": hw,
            "classifier": best_cls if cls_ok else None, "ordinal_beats_persistence": ord_ok}
