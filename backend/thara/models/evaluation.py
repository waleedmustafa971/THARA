"""Evaluation metrics and validation splitters.

No random row splits: all splitters are temporal (rolling origin) or spatial
(leave-one-state-out), so that evaluation reflects genuine forecasting skill.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


# ----------------------------------------------------------------- splitters
def rolling_origin_splits(rounds: pd.Series, min_train_rounds: int = 2):
    """Train on all rounds strictly before round r; test on r."""
    uniq = sorted(rounds.dropna().unique())
    for i in range(min_train_rounds, len(uniq)):
        test = uniq[i]
        yield f"origin:{test}", rounds.isin(uniq[:i]).values, (rounds == test).values


def leave_group_out_splits(groups: pd.Series, rounds: pd.Series | None = None):
    """Spatial holdout: each state held out in turn (all rounds)."""
    for g in sorted(groups.dropna().unique()):
        test = (groups == g).values
        yield f"holdout:{g}", ~test, test


# ------------------------------------------------------------------- metrics
def regression_metrics(y, yhat, lower=None, upper=None) -> dict:
    y, yhat = np.asarray(y, float), np.asarray(yhat, float)
    m = ~(np.isnan(y) | np.isnan(yhat))
    out = {"n": int(m.sum())}
    if m.sum() == 0:
        return out
    e = yhat[m] - y[m]
    out.update(mae=float(np.mean(np.abs(e))), rmse=float(np.sqrt(np.mean(e ** 2))), bias=float(np.mean(e)))
    if lower is not None and upper is not None:
        lo, up = np.asarray(lower, float)[m], np.asarray(upper, float)[m]
        out["interval_coverage"] = float(np.mean((y[m] >= lo) & (y[m] <= up)))
        out["interval_width"] = float(np.mean(up - lo))
    return out


def classification_metrics(y_true, p, threshold: float = 0.5) -> dict:
    # imported here: scikit-learn is needed to evaluate models, not to serve them
    from sklearn.metrics import (average_precision_score, brier_score_loss, f1_score, log_loss, precision_score,
                                 recall_score, roc_auc_score)
    y, p = np.asarray(y_true, int), np.clip(np.asarray(p, float), 1e-6, 1 - 1e-6)
    out = {"n": int(len(y)), "prevalence": float(y.mean()) if len(y) else np.nan}
    if len(y) == 0:
        return out
    yhat = (p >= threshold).astype(int)
    out.update(brier=float(brier_score_loss(y, p)), log_loss=float(log_loss(y, p, labels=[0, 1])),
               precision=float(precision_score(y, yhat, zero_division=0)),
               recall=float(recall_score(y, yhat, zero_division=0)),
               f1=float(f1_score(y, yhat, zero_division=0)),
               false_negative_rate=float(((yhat == 0) & (y == 1)).sum() / max(1, (y == 1).sum())))
    if len(np.unique(y)) == 2:
        out["roc_auc"] = float(roc_auc_score(y, p))
        out["pr_auc"] = float(average_precision_score(y, p))
    return out


def calibration_table(y_true, p, bins: int = 10) -> pd.DataFrame:
    y, p = np.asarray(y_true, int), np.asarray(p, float)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges) - 1, 0, bins - 1)
    rows = []
    for b in range(bins):
        m = idx == b
        if m.any():
            rows.append({"bin": b, "p_mean": float(p[m].mean()), "observed": float(y[m].mean()), "n": int(m.sum())})
    return pd.DataFrame(rows)


def ordinal_metrics(y_true, probs: np.ndarray, classes=(1, 2, 3, 4, 5)) -> dict:
    """probs: n × K matrix of class probabilities (ordered)."""
    y = np.asarray(y_true, int)
    probs = np.asarray(probs, float)
    k = np.array(classes)
    pred = k[np.argmax(probs, axis=1)]
    expected = probs @ k
    onehot = (y[:, None] == k[None, :]).astype(float)
    rps = np.mean(np.sum((np.cumsum(probs, 1) - np.cumsum(onehot, 1)) ** 2, axis=1) / (len(k) - 1))
    return {"n": int(len(y)), "ordinal_mae": float(np.mean(np.abs(pred - y))),
            "expected_phase_mae": float(np.mean(np.abs(expected - y))), "rps": float(rps),
            "accuracy": float(np.mean(pred == y)),
            "underestimate_rate": float(np.mean(pred < y)), "overestimate_rate": float(np.mean(pred > y))}


def confusion(y_true, y_pred, classes=(1, 2, 3, 4, 5)) -> pd.DataFrame:
    return pd.crosstab(pd.Categorical(y_true, classes), pd.Categorical(y_pred, classes),
                       rownames=["observed"], colnames=["predicted"], dropna=False)


def morans_i(values: np.ndarray, W: np.ndarray, permutations: int = 999, seed: int = 0) -> dict:
    """Global Moran's I with row-standardised weights and a permutation p-value."""
    x = np.asarray(values, float)
    m = ~np.isnan(x)
    x, W = x[m], W[np.ix_(m, m)]
    rs = W.sum(1)
    keep = rs > 0
    x, W = x[keep], W[np.ix_(keep, keep)]
    W = W / W.sum(1, keepdims=True)
    n = len(x)
    if n < 8:
        return {"I": np.nan, "p_value": np.nan, "n": n}
    z = x - x.mean()

    def _I(zz):
        return (n / W.sum()) * (zz @ W @ zz) / (zz @ zz)
    obs = _I(z)
    rng = np.random.default_rng(seed)
    sims = np.array([_I(rng.permutation(z)) for _ in range(permutations)])
    p = (1 + np.sum(np.abs(sims - sims.mean()) >= abs(obs - sims.mean()))) / (permutations + 1)
    return {"I": float(obs), "expected_I": float(-1 / (n - 1)), "p_value": float(p), "n": int(n)}


def local_morans_i(values: np.ndarray, W: np.ndarray, permutations: int = 999, seed: int = 0) -> pd.DataFrame:
    """Local Moran's I (LISA; Anselin 1995) with row-standardised weights and conditional permutation.

    For each unit i, the neighbours' values are replaced by random draws (without replacement) from the
    other n−1 units, holding x_i fixed. The pseudo p-value is one-sided in the direction of the observed
    statistic: (1 + #{I_sim at least as extreme}) / (permutations + 1). Benjamini–Hochberg q-values are
    returned because n tests are run at once (about 5% of units would be "significant" at p < 0.05 by
    chance alone). Units with a missing value or no observed neighbour get NaN and cluster "no data" /
    "no neighbours"; they are never imputed.
    """
    x = np.asarray(values, float)
    n = len(x)
    obs = ~np.isnan(x)
    Wm = W * obs[None, :]                      # neighbours must be observed
    k = Wm.sum(1)
    z = np.where(obs, x - np.nanmean(x), np.nan)
    m2 = np.nansum(z ** 2) / obs.sum()
    lag = np.where(k > 0, np.nan_to_num(Wm @ np.nan_to_num(z)) / np.where(k > 0, k, 1), np.nan)
    I = z / m2 * lag
    p = np.full(n, np.nan)
    rng = np.random.default_rng(seed)
    zo = np.nan_to_num(z)
    oi = np.flatnonzero(obs)
    for i in np.flatnonzero(obs & (k > 0)):
        others = oi[oi != i]
        ki = int(k[i])
        draws = np.argsort(rng.random((permutations, len(others))), axis=1)[:, :ki]
        sims = z[i] / m2 * zo[others][draws].mean(1)
        ext = (sims >= I[i]).sum() if I[i] >= 0 else (sims <= I[i]).sum()
        p[i] = (1 + ext) / (permutations + 1)
    q = np.full(n, np.nan)
    ok = ~np.isnan(p)
    if ok.any():
        ps = p[ok]
        order = np.argsort(ps)
        ranked = ps[order] * ok.sum() / (np.arange(ok.sum()) + 1)
        qv = np.minimum.accumulate(ranked[::-1])[::-1]
        tmp = np.empty_like(ps)
        tmp[order] = np.minimum(qv, 1)
        q[ok] = tmp
    quad = np.select([(z > 0) & (lag > 0), (z < 0) & (lag < 0), (z > 0) & (lag < 0), (z < 0) & (lag > 0)],
                     ["High-High", "Low-Low", "High-Low", "Low-High"], "not significant")
    cluster = np.where(~obs, "no data", np.where(k == 0, "no neighbours", np.where(p < 0.05, quad, "not significant")))
    return pd.DataFrame({"value": x, "local_i": I, "spatial_lag": lag, "p_value": p, "q_value_fdr": q,
                         "quadrant": np.where(obs & (k > 0), quad, None), "cluster": cluster,
                         "significant_fdr": q < 0.05, "n_neighbours": k.astype(int)})
