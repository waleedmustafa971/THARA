# THARA models

| | Model | Kind | Status | Beats its baseline? |
|---|---|---|---|---|
| [A](model_a_food_security.md) | Food-security forecasting (share, elevated class, ordinal phase) | ridge-logit, LightGBM, logistic, ordered logit | persistence is **primary** for the share; logistic is primary for the class | share: **no**; class: yes; ordinal: mixed |
| [B](model_b_bayesian_risk.md) | Bayesian hierarchical early-warning (v1.1: spatial round shocks) | exact Gibbs sampler, 4 chains | candidate | point MAE: **no** (0.119 vs 0.095). Threshold detection (≥ 20%): fewer false negatives, better AUC |
| [C](model_c_spatial.md) | Spatial dependence | global Moran's I and local LISA, permutation tests, FDR | analysis | n/a (diagnostic) |
| [D](model_d_environment.md) | Environmental stress and lags | z-score index, lag correlations with bootstrap CIs | analysis | n/a: associations are weak |
| [E](model_e_prices.md) | Staple price forecasting, composition-adjusted index, reporting-gap analysis | naive, seasonal naive, damped ETS, SARIMA; conformal intervals; market fixed effects | primary per commodity | only millet (SARIMA, small gain) |
| [F](model_f_displacement.md) | Displacement pressure and vulnerability | percentile-rank composite index | analysis (descriptive) | n/a: no predictive association found |
| [I](model_i_access_watch.md) | Health and humanitarian access watch (questions 4–5) | count of five warning signals, fixed thresholds | analysis (descriptive) | n/a: no access outcome to validate against |
| [G](model_g_optimisation.md) | Aid allocation | linear programme (HiGHS), efficiency or max-min equity | hypothetical | n/a |
| [H](model_h_scenarios.md) | Scenario simulation | Monte Carlo through Model B's posterior | hypothetical | n/a |

## Shared rules

* **Validation.** Rolling origin by IPC round: each fold trains on rounds strictly before the test round and needs
  ≥ 2 training rounds. That gives 3 test rounds: 2024-04, 2025-09 and 2026-02, n = 471 locality-rounds.
  Leave-one-state-out is reported as a spatial generalisation check but **not** used for selection.
  Price models are scored on the last 24 rolling origins (horizons 1–6 months); 24 earlier origins calibrate intervals.
* **Versions.** `model_versions` holds the current version of each model. When a new version is registered the
  previous one and its evaluations move to `model_version_history` / `model_evaluation_history`.
* **Selection.** A candidate becomes primary only if it beats the strongest baseline on the pooled rolling-origin
  metric. Otherwise the baseline stays primary and the registry says so.
* **False negatives** (missing a locality that deteriorated) are reported for every classifier and threshold.
* **Data volume.** Only six IPC rounds (Apr-21, Apr-22, Jun-23, Apr-24, Sep-25, Feb-26) and 189 localities exist.
  Every model here is `research_grade = experimental`.
* **Labelling.** Outputs are `model_estimate` / `model_forecast` with a disclaimer. They are never IPC
  classifications and never a famine determination.
* **Reproducibility.** Seeds are fixed (`20261204`). Each model version records the dataset snapshot, feature version,
  hyperparameters and code revision. Metrics are regenerated in [../generated/model_metrics.md](../generated/model_metrics.md).
