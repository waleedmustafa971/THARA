# Model B — Bayesian hierarchical early-warning model

`backend/thara/models/bayes.py`

## Model (version 1.1.0)

For locality *i* in state *s*, assessed in round *t*:

```
logit(share_it) = logit(previous share_i)          (persistence offset)
                + x_it'β                           (standardised drivers + missingness flags)
                + η_i,  η_i ~ N(a_s, τ_b²),  a_s ~ N(0, τ_a²)     (locality within state)
                + c_t,  c_t ~ N(μ, τ_c²),    μ ~ N(0, 1)          (round shock with drift)
                + ψ_t,i, ψ_t ~ ICAR(W, τ_ψ²) per round             (spatially structured round shock, v1.1)
                + ε,    ε ~ N(0, σ²)
β ~ N(0, 1);  σ², τ_a², τ_b², τ_c², τ_ψ² ~ Inv-Gamma(2, 0.5)
```

The offset makes persistence the nested special case: the drivers explain **deviations** from the last IPC result.
Without it, the random intercepts anchored localities to pre-war means and failed through the 2023 regime shift.
All full conditionals are conjugate, so sampling uses an exact Gibbs sampler.

**Spatial round shock (v1.1).** Model C showed that round-to-round changes cluster spatially and that v1.0 residuals
kept Moran's I ≈ 0.5. v1.1 adds, for each round, an intrinsic CAR field ψ_t on the rook adjacency of the 189
localities (494 shared borders, one connected component). Together with ε this is a BYM-type split of each round's
deviation into a spatially smooth part and an unstructured part. ψ_t is sampled exactly, as a block, in the
eigenbasis of the ICAR structure matrix; the sum-to-zero constraint is built in.

* A **static** spatial effect was deliberately not used. Deviations from persistence cluster *within* a round, but not
  in the same place every round, and a static field would extrapolate past deviations as the state effects already do.
* A forecast for a future round draws a **new** round shock c_new ~ N(μ, τ_c²) and a **new** spatial field ψ_new.
  ψ_new does not move the expected forecast; it makes neighbouring localities' errors correlated, which is what
  state and national totals need.
* In training, ψ absorbs spatially clustered shocks that v1.0 pushed into the locality effects η. That reduced the
  trend extrapolation behind v1.0's upward bias, which is why the point error also fell.

Fitted separately for Phase 3+ and Phase 4+ shares. Outputs per locality: posterior median, 90% interval,
P(share ≥ 20%), P(deterioration ≥ 5 pp), driver contributions, and data completeness. The fitted posterior is
saved (`data/analytical/models/model_b_*_v1.1.0.pkl`) and reused by the scenario engine (Model H).

## Convergence

4 chains × 12,000 sweeps (6,000 burn-in, thin 6), pooled into 4,000 draws.

| Target | max split R-hat | min ESS (μ, β) | max Geweke \|z\| |
|---|---|---|---|
| Phase 3+ | 1.010 | 521 | 3.24 |
| Phase 4+ | 1.006 | 667 | 2.88 |

Mixing is slower than in v1.0 (R-hat 1.002, ESS ≥ 2,000). The lowest ESS belongs to the missing-markets and
missing-displacement indicators, which are spatially clustered and partly confounded with ψ. All R-hat values are
≤ 1.01 and the largest Geweke |z| (μ, one chain) is about what 88 tests (4 chains × 22 parameters) produce by chance.
Treat the third decimal of those two coefficients with caution.

## Validation (rolling origin, same 471 rows as persistence)

| Metric | P3+ v1.1 | P3+ v1.0 | P3+ persistence | P4+ v1.1 | P4+ v1.0 | P4+ persistence |
|---|---|---|---|---|---|---|
| MAE (share) | 0.119 | 0.169 | **0.095** | 0.070 | 0.096 | **0.059** |
| Bias | +0.062 | +0.100 | −0.027 | +0.032 | +0.056 | −0.003 |
| 90% interval coverage | 0.97 | 0.82 | – | 0.80 | 0.75 | – |
| 90% coverage of **state** totals | 1.00 | 0.70 | – | 0.94 | 0.65 | – |
| Residual Moran's I (n-weighted mean of folds) | 0.34 | 0.50 | 0.29 | 0.29 | 0.46 | – |
| **Threshold (share ≥ 20%), decision p ≥ 0.5** | | | | | | |
| False-negative rate | **0.009** | 0.011 | 0.062 | **0.327** | 0.343 | 0.486 |
| Recall | **0.991** | 0.989 | 0.938 | **0.673** | 0.657 | 0.514 |
| Precision | 0.946 | 0.944 | **0.965** | 0.493 | 0.431 | **0.605** |
| Brier | **0.047** | 0.049 | 0.087 | **0.158** | 0.191 | 0.192 |
| ROC-AUC | **0.911** | 0.873 | 0.704 | **0.822** | 0.799 | 0.703 |

State totals are population-weighted shares of the localities with a baseline population (13–18 states per fold).
Per-fold Phase 3+ MAE: 0.102 / 0.122 / 0.124 (v1.0: 0.096 / 0.153 / 0.222). The v1.1 structure was chosen by
comparing it with v1.0 on these same three folds; with no further hold-out round, the v1.1 figures carry that
selection optimism.

**Interpretation.**
* As a point forecast, Model B is still **worse than persistence**: it remains biased upward, mostly in the 2026-02
  fold, when the national share fell for the first time since 2021. Status stays `candidate`, and it is never
  presented as a better share forecast.
* As an **early-warning ranking** of which localities will exceed 20%, it misses fewer localities than persistence
  (Phase 4+ false-negative rate 0.33 vs 0.49) and ranks better (AUC). The cost is more false alarms (precision 0.49 vs 0.61).
* Even so, **one in three** Phase 4+ threshold exceedances is missed at p ≥ 0.5.
* Locality intervals are now conservative for Phase 3+ (0.97 vs nominal 0.90) and still somewhat narrow for Phase 4+
  (0.80). State-level intervals are now honest; in v1.0 they covered only 65–70%.

## Estimated relationships (Phase 3+, posterior mean, 90% CrI, logit scale per SD)

| Driver | Mean | 90% CrI | P(>0) |
|---|---|---|---|
| neighbour gap (neighbours − own previous share) | +0.264 | 0.241 – 0.287 | 1.00 |
| conflict events / 100k (6 m) | +0.053 | 0.002 – 0.104 | 0.96 |
| sorghum price YoY | +0.025 | −0.041 – 0.092 | 0.74 |
| drought persistence | +0.018 | −0.018 – 0.056 | 0.80 |
| seasonal rainfall (% of avg) | −0.029 | −0.083 – 0.025 | 0.19 |
| NDVI (% of avg) | −0.016 | −0.064 – 0.032 | 0.29 |
| IDP share | −0.014 | −0.060 – 0.032 | 0.30 |
| civilian targeting (6 m) | −0.012 | −0.060 – 0.035 | 0.35 |
| drift μ (mean round shock) | +0.231 | −0.120 – 0.585 | 0.87 |

Only the spatial gradient and conflict have intervals that exclude zero. Once spatially clustered shocks are
modelled, the rainfall and drought effects that v1.0 reported (intervals just excluding zero) are **no longer
distinguishable from zero**: part of what v1.0 attributed to them was regional co-movement. Price and
displacement effects remain indistinguishable from zero. This feeds directly into Model H. The missing-markets
flag is positive (+0.21, 0.06 – 0.35): localities without current market data deteriorated more than predicted, an association in line with the
selection-bias finding in Model E.

## Prior sensitivity

Ten variants are stored in `art_model_b_prior_sensitivity`. The mean predicted share varies 0.47–0.51, and the
number of localities with P(≥ 20%) > 0.8 ranges from 146 to 159. Conclusions are stable. The lowest values come
from a tight drift prior, which approximates persistence, and from informative variance priors. Removing the
spatial round shock barely changes the *forecast* (0.505 vs 0.504): it mainly changes uncertainty and
the coefficients.

## Limitations

* Gaussian errors on the logit scale. Shares near 0 or 1 are clipped (ε = 0.025).
* Rook adjacency ignores travel time, front lines and sieges.
* Six rounds: τ_c and μ are weakly identified, which is why predictive intervals are wide.
* Slower mixing than v1.0 (see Convergence); about 4 minutes per target to fit.
