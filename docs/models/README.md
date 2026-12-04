# THARA models

| | Model | Kind | Status | Beats its baseline? |
|---|---|---|---|---|
| [A](model_a_food_security.md) | Food-security forecasting (share, elevated class, ordinal phase) | ridge-logit, LightGBM, logistic, ordered logit | persistence is **primary** for the share; logistic is primary for the class | share: **no**; class: yes; ordinal: mixed |
| [B](model_b_bayesian_risk.md) | Bayesian hierarchical early-warning | exact Gibbs sampler, 4 chains | candidate | point MAE: **no**. Threshold detection (≥ 20%): fewer false negatives |
| [C](model_c_spatial.md) | Spatial dependence | Moran's I, permutation tests | analysis | n/a (diagnostic) |
| [D](model_d_environment.md) | Environmental stress and lags | z-score index, lag correlations with bootstrap CIs | analysis | n/a: associations are weak |
| [E](model_e_prices.md) | Staple price forecasting | naive, seasonal naive, damped ETS, SARIMA | primary per commodity | only millet (SARIMA, small gain) |
| [F](model_f_displacement.md) | Displacement pressure and vulnerability | percentile-rank composite index | analysis (descriptive) | n/a: no predictive association found |
| [G](model_g_optimisation.md) | Aid allocation | linear programme (HiGHS), efficiency or max-min equity | hypothetical | n/a |
| [H](model_h_scenarios.md) | Scenario simulation | Monte Carlo through Model B's posterior | hypothetical | n/a |

## Shared rules

* **Validation.** Rolling origin by IPC round: each fold trains on rounds strictly before the test round and needs
  ≥ 2 training rounds. That gives 3 test rounds: 2024-04, 2025-09 and 2026-02, n = 471 locality-rounds.
  Leave-one-state-out is reported as a spatial generalisation check but **not** used for selection.
  Price models use 24 rolling origins with horizons 1–6 months.
* **Selection.** A candidate becomes primary only if it beats the strongest baseline on the pooled rolling-origin
  metric. Otherwise the baseline stays primary and the registry says so.
* **False negatives** (missing a locality that deteriorated) are reported for every classifier and threshold.
* **Data volume.** Only six IPC rounds (Apr-21, Apr-22, Jun-23, Apr-24, Sep-25, Feb-26) and 189 localities exist.
  Every model here is `research_grade = experimental`.
* **Labelling.** Outputs are `model_estimate` / `model_forecast` with a disclaimer. They are never IPC
  classifications and never a famine determination.
* **Reproducibility.** Seeds are fixed (`20261204`). Each model version records the dataset snapshot, feature version,
  hyperparameters and code revision. Metrics are regenerated in [../generated/model_metrics.md](../generated/model_metrics.md).
