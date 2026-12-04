# Model D — Environmental stress and lags

`backend/thara/models/analytics.py::model_d_environment`

## Environmental stress index (ESI)

For each locality and month in the growing season (June–November):

```
ESI = mean( z(rainfall deficit), z(NDVI deficit) ) + 0.25 × drought_persistence
```

z-scores use a 2015–2022 baseline for the **same calendar month** and locality. Inputs are WFP's CHIRPS rainfall
and MODIS NDVI aggregates, labelled `satellite_estimate`. Outside June–November the index is undefined, not
zero, because rainfall anomalies in the dry season are meaningless. Classes are shown on the Agricultural
Stress page and map layer `env_stress`.

## Lag analysis

Spearman correlation between each variable at lags 1–12 months before an IPC round and the **change** in the Phase 3+
share at that round. Confidence intervals come from 500 bootstrap resamples. n = 736 locality-rounds (483 at lag 9 for
seasonal series).

Strongest associations (full table in [../generated/model_metrics.md](../generated/model_metrics.md)):

| Variable | Lag (months) | ρ | 95% CI |
|---|---|---|---|
| 3-month rainfall (% of avg) | 9 | +0.26 | 0.18 – 0.32 |
| NDVI (% of avg) | 12 | −0.19 | −0.26 – −0.12 |
| seasonal rainfall (% of avg) | 12 | −0.17 | −0.24 – −0.10 |
| NDVI, seasonal | 12 | −0.17 | −0.24 – −0.10 |
| NDVI (% of avg) | 3 | −0.16 | −0.23 – −0.09 |
| seasonal rainfall | 9 | −0.16 | −0.24 – −0.08 |

**Findings.** All associations are **weak** (|ρ| ≤ 0.26). Signs are inconsistent across lags: the strongest one, rain at
lag 9, has the "wrong" sign. 20 correlations were tested, so a few nominally significant results are expected by
chance. Environmental conditions are not a strong standalone predictor of IPC change in 2021–2026, when conflict
dominates. In Model B, seasonal rainfall and drought persistence keep small effects in the expected direction.

**Limitations.** Admin-level satellite aggregates hide cropland/rangeland differences, and no crop mask is applied.
No crop production data below country level exists in the open sources.
