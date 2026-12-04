# Model B — Bayesian hierarchical early-warning model

`backend/thara/models/bayes.py`

## Model

For locality *i* in state *s*, assessed in round *t*:

```
logit(share_it) = logit(previous share_i)          (persistence offset)
                + x_it'β                           (standardised drivers + missingness flags)
                + η_i,  η_i ~ N(a_s, τ_b²),  a_s ~ N(0, τ_a²)     (locality within state)
                + c_t,  c_t ~ N(μ, τ_c²),    μ ~ N(0, 1)          (round shock with drift)
                + ε,    ε ~ N(0, σ²)
β ~ N(0, 1);  σ², τ_a², τ_b², τ_c² ~ Inv-Gamma(2, 0.5)
```

The offset makes persistence the nested special case: the drivers explain **deviations** from the last IPC result.
Without it, the random intercepts anchored localities to pre-war means and failed through the 2023 regime shift
(MAE 0.169 without offset). All full conditionals are conjugate, so sampling uses an exact Gibbs sampler.
A forecast for a future round draws a **new** round shock c_new ~ N(μ, τ_c²), so common national shocks widen the
predictive interval honestly.

Fitted separately for Phase 3+ and Phase 4+ shares. Outputs per locality: posterior median, 90% interval,
P(share ≥ 20%), P(deterioration ≥ 5 pp), driver contributions, and data completeness.

## Convergence

4 chains × 12,000 sweeps (6,000 burn-in, thin 6), pooled into 4,000 draws.

| Target | max split R-hat | min ESS (μ, β) | max Geweke \|z\| |
|---|---|---|---|
| Phase 3+ | 1.002 | 2,041 | 2.66 |
| Phase 4+ | 1.002 | 2,110 | 2.69 |

An earlier configuration (1 chain, 2,000 burn-in) showed Geweke |z| ≈ 4 for the drift μ, which only 6 rounds inform.
This was diagnosed with 4-chain R-hat and fixed by lengthening the burn-in.

## Validation (rolling origin, same 471 rows as persistence)

| Metric | Phase 3+ Bayes | Phase 3+ persistence | Phase 4+ Bayes | Phase 4+ persistence |
|---|---|---|---|---|
| MAE (share) | 0.169 | **0.095** | 0.096 | **0.059** |
| Bias | +0.100 | −0.027 | +0.056 | −0.003 |
| 90% interval coverage | 0.82 | – | 0.75 | – |
| **Threshold (share ≥ 20%), decision p ≥ 0.5** | | | | |
| False-negative rate | **0.011** | 0.062 | **0.343** | 0.486 |
| Recall | **0.989** | 0.938 | **0.657** | 0.514 |
| Precision | 0.944 | **0.965** | 0.431 | **0.605** |
| Brier | **0.049** | 0.087 | 0.191 | 0.192 |
| ROC-AUC | **0.873** | 0.704 | **0.799** | 0.703 |

**Interpretation.**
* As a point forecast, Model B is **worse than persistence**: it is biased upward. Status stays `candidate`, and it is
  never presented as a better share forecast.
* As an **early-warning ranking** of which localities will exceed 20% in Phase 3+ or Phase 4+, it misses fewer
  localities than persistence (Phase 4+ false-negative rate 0.34 vs 0.49) and ranks better (AUC). The cost is
  more false alarms.
* Even so, **one in three** Phase 4+ threshold exceedances is missed at p ≥ 0.5.
* The 90% intervals under-cover (0.82 and 0.75), so treat them as optimistic.

## Estimated relationships (Phase 3+, posterior mean, 90% CrI, logit scale per SD)

| Driver | Mean | 90% CrI | P(>0) |
|---|---|---|---|
| neighbour gap (neighbours − own previous share) | +0.263 | 0.233 – 0.293 | 1.00 |
| conflict events / 100k (6 m) | +0.059 | 0.000 – 0.115 | 0.95 |
| drought persistence | +0.041 | 0.002 – 0.079 | 0.96 |
| seasonal rainfall (% of avg) | −0.058 | −0.104 – −0.011 | 0.02 |
| sorghum price YoY | −0.027 | −0.075 – 0.020 | 0.17 |
| IDP share | −0.002 | −0.046 – 0.042 | 0.46 |
| NDVI (% of avg) | −0.009 | −0.054 – 0.038 | 0.36 |

The spatial gradient dominates. Rainfall deficit, drought persistence and conflict have the expected sign, and their
intervals barely exclude zero. **Price and displacement effects are not distinguishable from zero** in this panel.
The price sign is even slightly negative. This feeds directly into Model H.

## Prior sensitivity

Nine prior variants are stored in `art_model_b_prior_sensitivity`. The mean predicted share varies 0.46–0.51, and the
number of localities with P(≥ 20%) > 0.8 ranges from 139 to 160. Conclusions are stable except under a
tight drift prior, which approximates persistence.

## Limitations

* Gaussian errors on the logit scale. Shares near 0 or 1 are clipped (ε = 0.005).
* No explicit spatial random effect. Moran's I of the residuals is still 0.44–0.52 (Model C), so a CAR/BYM term is the
  obvious next step.
* Six rounds: τ_c and μ are weakly identified, which is why predictive intervals are wide.
