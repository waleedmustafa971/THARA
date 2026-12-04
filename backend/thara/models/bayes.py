"""MODEL B – Bayesian hierarchical early-warning model (Gibbs sampler).

    y_i = logit(clip(share_i))
    y_i = o_i + x_i'β + a_state(i) + b_locality(i) + c_round(i) + ε_i,   ε_i ~ N(0, σ²)
    c_t ~ N(0, τ_c²)   (round-level common shock; future rounds draw a NEW shock)
    o_i = logit(clip(previous IPC share))   (persistence offset)

The offset anchors the model on the last published IPC result: the hierarchy and
covariates explain DEVIATIONS from persistence (persistence is the nested model
β = 0, a = b = 0). Without it, random intercepts anchor localities to their
historical mean and fail through the 2023 regime shift. (Validated results with the
offset are in docs/models/model_b_bayesian_risk.md; the no-offset figure was not retained.)
    a_s ~ N(0, τ_a²),  b_l ~ N(0, τ_b²)
    β_0 ~ N(0, 10²),  β_k ~ N(0, s_β²) (standardised covariates)
    σ², τ_a², τ_b² ~ Inv-Gamma(a0, b0)

Optional spatial term (``spatial=True``, v1.1): a spatially structured round shock
    + ψ_{round(i), locality(i)},   ψ_t ~ ICAR(W, τ_ψ²)  independently per round,
i.e. a BYM-type split of each round's deviation into a spatially smooth part (ψ) and an
unstructured part (ε). W is the locality rook adjacency; ψ_t sums to zero on every
connected component (islands get ψ = 0). A FUTURE round draws a NEW field ψ_new, so
the spatial term does not move point forecasts: it makes neighbouring localities'
errors correlated, which is what state and national aggregates need. A static
(time-invariant) ICAR effect was not used: the out-of-fold residual clustering is
round-specific (Model C), and a static field would extrapolate past deviations, as the
state effects already do.

Fitted separately for Phase 3+ and Phase 4+ shares. Partial pooling across
states and localities handles sparse/irregular observation. Posterior predictive
draws give: credible intervals, P(Phase 3+ share ≥ 20%), P(Phase 4+ share ≥ 20%)
("meets the Phase-4 area threshold"), and P(deterioration).

The model NEVER classifies famine. Famine (IPC Phase 5 area classification)
requires IPC protocols, evidence on mortality and nutrition, and the Famine
Review Committee. Outputs are model-based risk estimates only.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.linalg import solve_triangular
from scipy.special import expit, logit
from threadpoolctl import threadpool_limits

from thara.models import evaluation as ev
from thara.models import registry as reg
from thara.models.design import Design, completeness, observation_status

log = logging.getLogger(__name__)
SEED = 20261204
VERSION = "1.1.0"  # 1.1: spatially structured round shocks (BYM-type), see module docstring
# Level-free covariates only: the persistence offset already carries the previous IPC level; including lagged
# levels made the model revert to the TRAINING-period mean (fold 2024-04 bias −0.17).
DOMAINS = ["spatial_gradient", "environment", "conflict", "displacement", "markets"]
EPS = 0.025  # half the 5% reporting granularity of IPC shares; avoids extreme logits for 0/1
DATASETS = ["ipc_sdn", "wfp_rainfall_sdn", "wfp_ndvi_sdn", "hapi_conflict_events", "iom_dtm_sdn",
            "wfp_food_prices_sdn", "cod_ps_sdn"]


@dataclass
class Prior:
    beta_sd: float = 1.0
    drift_sd: float = 1.0
    a0: float = 2.0
    b0: float = 0.5


class SpatialBasis:
    """Eigenbasis of the ICAR structure matrix R = D − W (binary, symmetric adjacency).

    ψ = U₊ z with z_k ~ N(0, τ²/λ_k) over the non-null eigenvectors is exactly the ICAR prior with a
    sum-to-zero constraint on every connected component (the null space of R is spanned by component
    indicators). Sampling z by blocks is exact, with no single-site updates and no explicit constraint step.
    """

    def __init__(self, ids: list[str], edges: list[tuple[str, str]]):
        self.ids = list(ids)
        self.index = {g: i for i, g in enumerate(self.ids)}
        N = len(self.ids)
        W = np.zeros((N, N))
        for a, b in edges:
            if a in self.index and b in self.index and a != b:
                W[self.index[a], self.index[b]] = W[self.index[b], self.index[a]] = 1.0
        lam, U = np.linalg.eigh(np.diag(W.sum(1)) - W)
        keep = lam > 1e-8 * max(1.0, lam.max())
        self.lam, self.U = lam[keep], U[:, keep]
        self.n_components = int((~keep).sum())
        self.n_edges = int(W.sum() / 2)

    def rows(self, geo_ids) -> np.ndarray:
        """Basis rows for the given localities; localities outside the graph get a zero row (ψ = 0)."""
        out = np.zeros((len(geo_ids), self.U.shape[1]))
        for r, g in enumerate(geo_ids):
            j = self.index.get(g)
            if j is not None:
                out[r] = self.U[j]
        return out


def load_spatial_basis() -> SpatialBasis:
    from thara.storage import db
    with db.session(read_only=True) as con:
        ids = con.execute("SELECT geo_id FROM geo_units WHERE level=2 ORDER BY geo_id").df().geo_id.tolist()
        adj = con.execute("SELECT geo_id, neighbor_id FROM geo_adjacency WHERE level=2").df()
    return SpatialBasis(ids, list(zip(adj.geo_id, adj.neighbor_id)))


class HierarchicalGibbs:
    # burn-in of 6000 sweeps: the drift hyper-mean μ (only 6 rounds inform it) mixes slowly; shorter burn-in
    # left Geweke |z| ≈ 4 for μ (diagnosed 2026-12-04; split R-hat was already < 1.01)
    def __init__(self, domains=DOMAINS, prior: Prior | None = None, n_iter=12000, burn=6000, thin=6, seed=SEED,
                 spatial: bool = True, basis: SpatialBasis | None = None):
        self.domains, self.prior = domains, prior or Prior()
        self.n_iter, self.burn, self.thin, self.seed = n_iter, burn, thin, seed
        self.spatial = spatial
        self.basis = basis if basis is not None else (load_spatial_basis() if spatial else None)

    @staticmethod
    def offset_col(target: str) -> str:
        return "lag_phase3plus_share" if target == "phase3plus_share" else "lag_phase4plus_share"

    def fit(self, df: pd.DataFrame, target: str):
        # many tiny dense operations per sweep: multi-threaded BLAS is ~20× slower here (thread hand-off)
        with threadpool_limits(limits=1):
            return self._fit(df, target)

    def _fit(self, df: pd.DataFrame, target: str):
        """Exact Gibbs sampler (all full conditionals are conjugate; no ad-hoc moves).

        Hierarchical centring: locality effects η_l ~ N(a_state, τ_b²), state effects a_s ~ N(0, τ_a²);
        round shocks c_t ~ N(μ, τ_c²) with drift hyper-mean μ ~ N(0, drift_sd²). There is no separate
        fixed intercept, so μ carries the mean drift with uncertainty that reflects the number of rounds.
        """
        rng = np.random.default_rng(self.seed)
        self.design = Design(self.domains).fit(df)
        X = self.design.transform(df).values
        self.offset_name = self.offset_col(target)
        off = logit(df[self.offset_name].clip(EPS, 1 - EPS).values)
        y = logit(df[target].clip(EPS, 1 - EPS).values) - off
        self.states = {s: i for i, s in enumerate(sorted(df.adm1_id.unique()))}
        self.locs = {g: i for i, g in enumerate(sorted(df.geo_id.unique()))}
        self.rounds = {r: i for i, r in enumerate(sorted(df["round"].unique()))}
        si = df.adm1_id.map(self.states).values
        li = df.geo_id.map(self.locs).values
        ti = df["round"].map(self.rounds).values
        n, p = X.shape
        S, L, T = len(self.states), len(self.locs), len(self.rounds)
        loc_state = np.zeros(L, dtype=int)
        loc_state[li] = si
        m_s = np.bincount(loc_state, minlength=S)
        pr = self.prior
        prior_prec = np.eye(p) / pr.beta_sd ** 2
        beta, a, eta, c, mu = np.zeros(p), np.zeros(S), np.zeros(L), np.zeros(T), 0.0
        s2, ta2, tb2, tc2 = 1.0, 0.25, 0.25, 0.25
        nl, nt = np.bincount(li, minlength=L), np.bincount(ti, minlength=T)
        XtX = X.T @ X
        # spatial round shocks: per round t, ψ_t(rows) = B_t z_t with z_t ~ N(0, τ_ψ² Λ⁻¹)
        psi, tp2 = np.zeros(n), 0.1
        if self.spatial:
            Brow = self.basis.rows(df.geo_id.values)
            lam = self.basis.lam
            K = len(lam)
            rows_t = [np.flatnonzero(ti == t) for t in range(T)]
            G = np.stack([Brow[r].T @ Brow[r] for r in rows_t])          # (T, K, K)
            z = np.zeros((T, K))
        keys = ("beta", "a", "b", "c", "mu", "s2", "ta2", "tb2", "tc2", "tp2")
        draws = {k: [] for k in keys}
        for it in range(self.n_iter):
            r = y - eta[li] - c[ti] - psi
            cov = np.linalg.inv(XtX / s2 + prior_prec)
            beta = rng.multivariate_normal(cov @ (X.T @ r / s2), cov)
            xb = X @ beta
            r = y - xb - c[ti] - psi
            pe = nl / s2 + 1 / tb2
            eta = rng.normal((np.bincount(li, weights=r, minlength=L) / s2 + a[loc_state] / tb2) / pe, np.sqrt(1 / pe))
            pa = m_s / tb2 + 1 / ta2
            a = rng.normal((np.bincount(loc_state, weights=eta, minlength=S) / tb2) / pa, np.sqrt(1 / pa))
            r = y - xb - eta[li] - psi
            pc = nt / s2 + 1 / tc2
            c = rng.normal((np.bincount(ti, weights=r, minlength=T) / s2 + mu / tc2) / pc, np.sqrt(1 / pc))
            pm = T / tc2 + 1 / pr.drift_sd ** 2
            mu = rng.normal((c.sum() / tc2) / pm, np.sqrt(1 / pm))
            if self.spatial:
                r = y - xb - eta[li] - c[ti]
                prior_diag = lam / tp2
                for t, rt in enumerate(rows_t):
                    A = G[t] / s2
                    A[np.diag_indices(K)] += prior_diag
                    Lc = np.linalg.cholesky(A)
                    w = solve_triangular(Lc, Brow[rt].T @ r[rt] / s2, lower=True)
                    # z = A⁻¹b + L⁻ᵀξ = L⁻ᵀ(L⁻¹b + ξ)  ~  N(A⁻¹b, A⁻¹)
                    z[t] = solve_triangular(Lc.T, w + rng.normal(size=K), lower=False)
                psi = np.einsum("nk,nk->n", Brow, z[ti])
                tp2 = 1 / rng.gamma(pr.a0 + T * K / 2, 1 / (pr.b0 + np.sum(z ** 2 * lam[None]) / 2))
            resid = y - xb - eta[li] - c[ti] - psi
            s2 = 1 / rng.gamma(pr.a0 + n / 2, 1 / (pr.b0 + resid @ resid / 2))
            ta2 = 1 / rng.gamma(pr.a0 + S / 2, 1 / (pr.b0 + a @ a / 2))
            db = eta - a[loc_state]
            tb2 = 1 / rng.gamma(pr.a0 + L / 2, 1 / (pr.b0 + db @ db / 2))
            dc = c - mu
            tc2 = 1 / rng.gamma(pr.a0 + T / 2, 1 / (pr.b0 + dc @ dc / 2))
            if it >= self.burn and (it - self.burn) % self.thin == 0:
                for k, v in zip(keys, (beta, a, eta, c, mu, s2, ta2, tb2, tc2, tp2)):
                    draws[k].append(np.copy(v) if isinstance(v, np.ndarray) else v)
        self.draws = {k: np.array(v) for k, v in draws.items()}
        self.columns = list(self.design.columns)
        self.target = target
        return self

    def predictive(self, df: pd.DataFrame, seed: int | None = None, X_override: np.ndarray | None = None):
        """Posterior predictive draws of the share (D × n). Unseen localities draw η from their state's
        distribution (or a new state's); a FUTURE round always draws a new shock c_new ~ N(μ, τ_c²)."""
        rng = np.random.default_rng(self.seed + 1 if seed is None else seed)
        X = self.design.transform(df).values if X_override is None else X_override
        D, n = len(self.draws["s2"]), len(df)
        mu = self.draws["beta"] @ X.T
        si = df.adm1_id.map(self.states).values
        li = df.geo_id.map(self.locs).values
        a_draw = np.where(pd.isna(si), rng.normal(0, 1, (D, n)) * np.sqrt(self.draws["ta2"])[:, None],
                          self.draws["a"][:, np.nan_to_num(si, nan=0).astype(int)])
        eta = np.where(pd.isna(li), a_draw + rng.normal(0, 1, (D, n)) * np.sqrt(self.draws["tb2"])[:, None],
                       self.draws["b"][:, np.nan_to_num(li, nan=0).astype(int)])
        c_new = (self.draws["mu"] + rng.normal(0, 1, D) * np.sqrt(self.draws["tc2"]))[:, None]
        eps = rng.normal(0, 1, (D, n)) * np.sqrt(self.draws["s2"])[:, None]
        off = logit(df[self.offset_name].clip(EPS, 1 - EPS).values)[None, :]
        psi = 0.0
        if self.spatial:  # a new round → a new spatially correlated field, shared by neighbouring rows
            lam = self.basis.lam
            zf = rng.normal(0, 1, (D, len(lam))) * np.sqrt(self.draws["tp2"][:, None] / lam[None, :])
            psi = zf @ self.basis.rows(df.geo_id.values).T
        return expit(off + mu + eta + c_new + psi + eps)

    def coef_summary(self) -> pd.DataFrame:
        B = np.column_stack([self.draws["mu"], self.draws["beta"]])
        return pd.DataFrame({"term": ["drift μ (mean round shock, logit)"] + self.columns, "mean": B.mean(0),
                             "sd": B.std(0), "q05": np.quantile(B, 0.05, 0), "q95": np.quantile(B, 0.95, 0),
                             "p_positive": (B > 0).mean(0)})

    def diagnostics(self) -> dict:
        """Convergence diagnostics for μ and β.

        * split R-hat across chains (Gelman–Rubin; < 1.01 indicates agreement), when ≥ 2 chains;
        * Geweke z per chain (first 10% vs last 50%) with ESS-corrected variances — the naive
          i.i.d. variance overstates z for autocorrelated chains;
        * total effective sample size across chains.
        """
        chains = getattr(self, "chains", None) or [np.column_stack([self.draws["mu"], self.draws["beta"]])]
        P = chains[0].shape[1]
        zmax, ess_tot = 0.0, np.zeros(P)
        for C in chains:
            D = len(C)
            a, b = C[: D // 10], C[D // 2:]
            ea = np.array([_ess(a[:, j]) for j in range(P)])
            eb = np.array([_ess(b[:, j]) for j in range(P)])
            z = (a.mean(0) - b.mean(0)) / np.sqrt(a.var(0) / ea + b.var(0) / eb + 1e-12)
            zmax = max(zmax, float(np.max(np.abs(z))))
            ess_tot += np.array([_ess(C[:, j]) for j in range(P)])
        rhat = float("nan")
        if len(chains) > 1:
            n = min(len(c) for c in chains) // 2
            S = np.stack([h for c in chains for h in (c[:n], c[n:2 * n])])  # (2m, n, P)
            W = S.var(1, ddof=1).mean(0)
            Bv = n * S.mean(1).var(0, ddof=1)
            rhat = float(np.max(np.sqrt(((n - 1) / n * W + Bv / n) / W)))
        return {"chains": len(chains), "max_split_rhat": rhat, "max_abs_geweke_z": zmax,
                "min_ess_beta": float(ess_tot.min()),
                "draws": int(len(self.draws["s2"])), "sigma_mean": float(np.sqrt(self.draws["s2"]).mean()),
                "tau_round_mean": float(np.sqrt(self.draws["tc2"]).mean()),
                "tau_state_mean": float(np.sqrt(self.draws["ta2"]).mean()),
                "tau_locality_mean": float(np.sqrt(self.draws["tb2"]).mean()),
                "tau_spatial_mean": float(np.sqrt(self.draws["tp2"]).mean()) if self.spatial else None}


def _ess(x: np.ndarray) -> float:
    """Effective sample size (initial positive sequence, truncated at autocorrelation < 0.05)."""
    x = x - x.mean()
    ac = np.correlate(x, x, "full")[len(x) - 1:] / (x @ x + 1e-12)
    s = 0.0
    for k in range(1, len(ac)):
        if ac[k] < 0.05:
            break
        s += ac[k]
    return len(x) / (1 + 2 * s)


def fit_chains(df: pd.DataFrame, target: str, n_chains: int = 4, **kw) -> HierarchicalGibbs:
    """Run independent chains (different seeds) and pool their draws; keeps per-chain μ/β for R-hat."""
    kw.pop("seed", None)
    if kw.get("spatial") and kw.get("basis") is None:
        kw["basis"] = load_spatial_basis()
    models = [HierarchicalGibbs(seed=SEED + k, **kw).fit(df, target) for k in range(n_chains)]
    m = models[0]
    m.chains = [np.column_stack([x.draws["mu"], x.draws["beta"]]) for x in models]
    m.draws = {k: np.concatenate([x.draws[k] for x in models], 0) for k in m.draws}
    return m


def summarize_draws(draws: np.ndarray, lag: np.ndarray, threshold=0.2, deterioration=0.05):
    return {
        "mean": draws.mean(0), "median": np.median(draws, 0), "q05": np.quantile(draws, 0.05, 0),
        "q95": np.quantile(draws, 0.95, 0), "p_ge_threshold": (draws >= threshold - 1e-9).mean(0),
        "p_deterioration": np.where(np.isnan(lag), np.nan, (draws > (lag + deterioration)[None, :]).mean(0)),
    }


def evaluate(panel: pd.DataFrame, basis: SpatialBasis | None = None):
    p = panel[panel.lag_phase3plus_share.notna()].reset_index(drop=True)
    basis = basis or load_spatial_basis()
    rows, calib, resid = [], [], []
    for fold, trm, tem in ev.rolling_origin_splits(p["round"], 2):
        tr, te = p[trm], p[tem]
        for target, thr_target in (("phase3plus_share", "area_phase_ge3"), ("phase4plus_share", "phase4_threshold")):
            m = HierarchicalGibbs(n_iter=8000, burn=5000, thin=3, basis=basis).fit(tr, target)
            dr = m.predictive(te)
            s = summarize_draws(dr, te[target.replace("phase", "lag_phase", 1)].values)
            met = ev.regression_metrics(te[target], s["median"], s["q05"], s["q95"])
            y_bin = (te[target] >= 0.2 - 1e-9).astype(int)
            cm = ev.classification_metrics(y_bin, s["p_ge_threshold"])
            rows.append({"model": f"bayes_{target}", "split_strategy": "rolling_origin", "fold": fold, "n": len(te),
                         "metrics": met | {f"thr_{k}": v for k, v in cm.items() if k != "n"}})
            # same-rows persistence baseline for the threshold task (last IPC share ≥ 20% → 0.95 else 0.05)
            lag = te[target.replace("phase", "lag_phase", 1)]
            p_pers = np.where(lag >= 0.2 - 1e-9, 0.95, 0.05)
            cm_p = ev.classification_metrics(y_bin, p_pers)
            rows.append({"model": f"persistence_{target}", "split_strategy": "rolling_origin", "fold": fold,
                         "n": len(te), "metrics": ev.regression_metrics(te[target], lag)
                         | {f"thr_{k}": v for k, v in cm_p.items() if k != "n"}})
            c = ev.calibration_table(y_bin, s["p_ge_threshold"])
            c["target"], c["fold"] = target, fold
            calib.append(c)
            if target == "phase3plus_share":
                resid.append(pd.DataFrame({"geo_id": te.geo_id.values, "round": te["round"].values,
                                           "resid": te[target].values - s["mean"]}))
    return rows, pd.concat(calib, ignore_index=True), pd.concat(resid, ignore_index=True)


def baseline_comparison(rows: list[dict]) -> pd.DataFrame:
    """Pooled (fold-size weighted) Bayes vs persistence on identical rows; lower is better except recall/AUC."""
    keys = ["mae", "bias", "thr_false_negative_rate", "thr_recall", "thr_precision", "thr_brier", "thr_roc_auc"]
    out = []
    for r in rows:
        out += [{"model": r["model"], "metric": k, "value": r["metrics"].get(k), "n": r["n"]} for k in keys]
    d = pd.DataFrame(out).dropna(subset=["value"])
    d["w"] = d.value * d.n
    g = d.groupby(["model", "metric"], as_index=False).agg(w=("w", "sum"), n=("n", "sum"))
    g["value"] = g.w / g.n
    g["target"] = g.model.str.split("_", n=1).str[1]
    g["model"] = g.model.str.split("_", n=1).str[0]
    return g.pivot_table(index=["target", "metric"], columns="model", values="value").reset_index()


def prior_sensitivity(train: pd.DataFrame, fc: pd.DataFrame, target="phase3plus_share",
                      basis: SpatialBasis | None = None) -> pd.DataFrame:
    basis = basis or load_spatial_basis()
    out = []
    variants = {"baseline (β sd 1, IG(2,0.5))": Prior(), "tight β (sd 0.25)": Prior(beta_sd=0.25),
                "wide β (sd 4)": Prior(beta_sd=4.0), "diffuse variances IG(1,0.1)": Prior(a0=1.0, b0=0.1),
                "informative variances IG(5,2)": Prior(a0=5.0, b0=2.0),
                "drift prior tight (sd 0.1, ≈ persistence)": Prior(drift_sd=0.1),
                "drift prior wide (sd 5)": Prior(drift_sd=5.0)}
    for name, pri in variants.items():
        m = HierarchicalGibbs(prior=pri, n_iter=8000, burn=5000, thin=3, basis=basis).fit(train, target)
        s = summarize_draws(m.predictive(fc), fc["lag_phase3plus_share"].values)
        out.append({"variant": name, "mean_predicted_share": float(np.mean(s["mean"])),
                    "mean_p_ge_20pct": float(np.mean(s["p_ge_threshold"])),
                    "n_localities_p_ge_20pct_over_0.8": int(np.sum(s["p_ge_threshold"] > 0.8)),
                    "mean_ci90_width": float(np.mean(s["q95"] - s["q05"]))})
    # structural sensitivity: drop spatial and non-IPC domains
    for name, kw in (("no spatial gradient covariate", {"domains": [d for d in DOMAINS if d != "spatial_gradient"]}),
                     ("spatial gradient covariate only", {"domains": ["spatial_gradient"]}),
                     ("no spatial round shock (v1.0 structure)", {"spatial": False})):
        m = HierarchicalGibbs(n_iter=8000, burn=5000, thin=3, basis=basis, **kw).fit(train, target)
        s = summarize_draws(m.predictive(fc), fc["lag_phase3plus_share"].values)
        out.append({"variant": name, "mean_predicted_share": float(np.mean(s["mean"])),
                    "mean_p_ge_20pct": float(np.mean(s["p_ge_threshold"])),
                    "n_localities_p_ge_20pct_over_0.8": int(np.sum(s["p_ge_threshold"] > 0.8)),
                    "mean_ci90_width": float(np.mean(s["q95"] - s["q05"]))})
    return pd.DataFrame(out)


def missing_evidence_uncertainty(model: HierarchicalGibbs, fc: pd.DataFrame) -> pd.DataFrame:
    """How much would predictive uncertainty change if each missing domain were observed?
    Approximated by comparing CI width of rows with vs without each domain observed."""
    dr = model.predictive(fc)
    width = np.quantile(dr, 0.95, 0) - np.quantile(dr, 0.05, 0)
    avail = model.design.availability(fc)
    rows = []
    for d in model.domains:
        has = np.array([a[d] for a in avail])
        rows.append({"domain": d, "n_observed": int(has.sum()), "n_missing": int((~has).sum()),
                     "mean_ci90_width_observed": float(width[has].mean()) if has.any() else np.nan,
                     "mean_ci90_width_missing": float(width[~has].mean()) if (~has).any() else np.nan})
    return pd.DataFrame(rows)


def fitted_path(target: str):
    from thara.config import settings
    return settings.analytical_dir / "models" / f"model_b_{target}_v{VERSION}.pkl"


def save_fitted(m: HierarchicalGibbs, target: str) -> None:
    """Persist the published fit so the scenario engine uses exactly the same posterior (and does not refit)."""
    import pickle
    p = fitted_path(target)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    with open(tmp, "wb") as f:
        pickle.dump(m, f, protocol=pickle.HIGHEST_PROTOCOL)
    tmp.replace(p)


def load_fitted(target: str) -> HierarchicalGibbs | None:
    """Load the pipeline's own fitted model (a local file written by `run`; never user-supplied)."""
    import pickle
    p = fitted_path(target)
    if not p.exists():
        return None
    with open(p, "rb") as f:
        return pickle.load(f)


def run(panel: pd.DataFrame, forecast: pd.DataFrame) -> dict:
    basis = load_spatial_basis()
    rows, calib, resid = evaluate(panel, basis)
    reg.store_artifact("model_b_calibration", calib)
    reg.store_artifact("model_b_vs_persistence", baseline_comparison(rows))
    reg.store_artifact("model_b_oof_residuals", resid)
    train = panel[panel.lag_phase3plus_share.notna()].reset_index(drop=True)
    fc = forecast[forecast.lag_phase3plus_share.notna()].reset_index(drop=True)
    out = {}
    for target in ("phase3plus_share", "phase4plus_share"):
        mid = f"model_b_bayes_{target.split('_')[0]}"
        m = fit_chains(train, target, n_chains=4, basis=basis)
        save_fitted(m, target)
        diag = m.diagnostics()
        reg.store_artifact(f"{mid}_coefficients", m.coef_summary())
        dr = m.predictive(fc)
        lagcol = "lag_phase3plus_share" if target == "phase3plus_share" else "lag_phase4plus_share"
        s = summarize_draws(dr, fc[lagcol].values)
        avail = m.design.availability(fc)
        comp = completeness(avail)
        B = m.draws["beta"].mean(0)
        Xf = m.design.transform(fc)
        contrib = [dict(sorted(((k, round(float(v), 4)) for k, v in (row * B).items()), key=lambda kv: -abs(kv[1]))[:6])
                   for _, row in Xf.iterrows()]
        preds = pd.DataFrame({
            "geographic_id": fc.geo_id, "geographic_level": "adm2", "target": target,
            "issue_date": fc.issue_month.dt.date, "target_period_start": fc.ps.dt.date,
            "target_period_end": (fc.ps + pd.offsets.MonthEnd(0)).dt.date, "horizon_months": 3,
            "point": s["median"], "lower": s["q05"], "upper": s["q95"], "interval_level": 0.9,
            "probabilities": [{"p_share_ge_20pct": round(float(a), 4),
                               "p_deterioration_5pp": None if np.isnan(b) else round(float(b), 4)}
                              for a, b in zip(s["p_ge_threshold"], s["p_deterioration"])],
            "contributions": contrib, "inputs_available": avail, "data_completeness": comp,
            "observation_status": [observation_status(c) for c in comp], "data_nature": "model_estimate"})
        reg.register_model(
            mid, VERSION, f"Model B – Bayesian hierarchical ({target})", "bayesian_hierarchical",
            status="candidate", research_grade="experimental", datasets=DATASETS,
            hyperparameters={"prior": vars(Prior()), "n_iter": m.n_iter, "burn": m.burn, "thin": m.thin,
                             "spatial_round_shock": "ICAR on rook adjacency, new field per round",
                             "adjacency": {"nodes": len(basis.ids), "edges": basis.n_edges,
                                           "components": basis.n_components},
                             "diagnostics": diag}, seed=SEED,
            training_period=f"{train['round'].min()} – {train['round'].max()}", n_train=len(train),
            target=f"logit({target})", features=m.columns,
            validation_strategy="rolling origin by IPC round", horizon="3 months",
            notes="State and locality random intercepts plus a spatially structured (ICAR) shock per round; "
                  "Gibbs sampling; P(share ≥ 20%) is a model probability, not an IPC classification.")
        reg.record_evaluations(mid, VERSION, [r for r in rows if r["model"] == f"bayes_{target}"])
        reg.record_predictions(mid, VERSION, preds)
        out[target] = diag
        if target == "phase3plus_share":
            reg.store_artifact("model_b_prior_sensitivity", prior_sensitivity(train, fc, basis=basis))
            reg.store_artifact("model_b_missing_evidence", missing_evidence_uncertainty(m, fc))
            out["model"] = m
    return out
