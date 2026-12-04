# Model A — Acute food-insecurity forecasting

`backend/thara/models/food_security.py`

## Question

Given everything known at issue time, what will the next IPC **current** analysis show for each locality,
about 3 months ahead? Targets are built from IPC current analyses, never from projections:

| Target | Definition | Task |
|---|---|---|
| `phase3plus_share` | share of the analysed population in Phase 3+ | regression on the logit scale |
| `elevated` | derived area phase ≥ 3 (IPC 20% rule applied to published phase populations) | binary |
| `area_phase` | derived area phase 1–5 | ordinal |

The *derived* area phase applies the IPC 20% rule to published populations. It is labelled `derived` and is not
the IPC's own area classification. The official area phase from the IPC GeoJSON is shown separately.

## Features (by domain)

| Domain | Features |
|---|---|
| IPC history | previous Phase 3+ and Phase 4+ share (publication lag respected) |
| spatial | neighbour mean of the previous Phase 3+ share, weighted by shared border length; neighbour gap (neighbours − own) |
| environment | seasonal rainfall and NDVI (% of average), drought persistence |
| conflict | events and civilian-targeting events per 100k over the last 6 months (ACLED aggregates via HAPI) |
| displacement | IDPs / baseline population (IOM DTM) |
| markets | sorghum price, year on year |

Round-level variables (lean season, months since last IPC) are **excluded**. With six rounds they are confounded
with round shocks: the only lean-season training round is Jun-2023, the start of the war. A missing feature
becomes the training mean plus a per-domain missingness flag, and availability is stored per prediction.

## Candidates and baselines

* `baseline_persistence`: the last published share.
* `baseline_state_climatology`: the state mean of earlier rounds.
* `ridge_logit_ipc_only`, `ridge_logit_no_spatial`, `ridge_logit_full`, `lightgbm_full`.
* Intervals: temporal split-conformal, 80%.
* Benchmark: IPC's own projection, scored only on the subset of rows where a matching projection exists.

## Results (rolling origin, n = 471, 3 folds)

| Model | MAE | RMSE | Bias | 80% interval coverage |
|---|---|---|---|---|
| **baseline_persistence** (primary) | **0.0946** | 0.1221 | −0.027 | 0.85 |
| ridge_logit_ipc_only | 0.0963 | 0.1185 | +0.012 | 0.82 |
| lightgbm_full | 0.1135 | 0.1394 | −0.016 | 0.91 |
| ridge_logit_full | 0.1287 | 0.1562 | +0.044 | 0.69 |
| ridge_logit_no_spatial | 0.1327 | 0.1591 | +0.017 | 0.80 |
| baseline_state_climatology | 0.1354 | 0.1647 | −0.105 | 0.82 |

**No covariate model beats persistence**, so persistence is the primary share forecast. Adding drivers made
temporal out-of-sample error worse. Under **leave-one-state-out**, the covariate models do beat persistence
(ridge_logit_full 0.088 vs 0.102). That suggests the drivers carry cross-sectional information that does not
transfer forward in time across the 2023 regime shift.

**IPC projection benchmark (same 183 rows):** IPC projection MAE 0.024, persistence 0.055, best THARA candidate 0.082.
IPC's own analysts outperform every THARA model by a wide margin. THARA is not a substitute for IPC projections.

### Classification: elevated (area phase ≥ 3)

| Model | Brier | ROC-AUC | False-negative rate |
|---|---|---|---|
| **logistic_full** (primary) | **0.058** | **0.889** | 0.022 |
| lightgbm_classifier | 0.059 | 0.817 | 0.013 |
| baseline_persistence | 0.087 | 0.704 | 0.062 |

Prevalence is about 0.94: nearly every locality is already elevated, so the task is easy and AUC is computed on few negatives.

### Ordinal phase

| Model | RPS | Ordinal MAE | Underestimate rate |
|---|---|---|---|
| ordered logit (primary) | **0.061** | 0.352 | **0.093** |
| persistence | 0.076 | **0.304** | 0.185 |

The ordered logit gives better-calibrated phase probabilities (RPS). It halves the rate of underestimating the
phase, which is the false-negative direction. Its modal phase is less often exactly right than persistence.

## Limitations

* Six IPC rounds. Covariate effects are estimated mainly across space, not time.
* Coverage changes between rounds. Some localities were not analysed and are excluded, never zero-filled.
* The derived area phase uses published populations, which are rounded. Rounding noise near the 20% cut-off flips classes.
