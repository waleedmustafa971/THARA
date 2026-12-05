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

## Cropland-masked variables and state production (v1.1.0)

Five variables were added to the same lag analysis (the original 20 rows are unchanged, bit for bit):
cropland FPAR z-score (monthly and Jul–Oct season mean), ASAP's season-cumulative cropland FPAR, SPI-3 over cropland
(all JRC ASAP, cropland-weighted to localities) and the state sorghum + millet production anomaly (FEWS NET; used only
from April after the harvest, for at most 18 months).

| Variable | Lag | ρ | 95% CI | n |
|---|---|---|---|---|
| SPI-3 over cropland | 6 | +0.31 | 0.24 – 0.36 | 721 |
| SPI-3 over cropland | 1 | −0.21 | −0.28 – −0.13 | 674 |
| cropland FPAR z | 12 | −0.20 | −0.27 – −0.14 | 822 |
| SPI-3 over cropland | 9 | +0.20 | 0.13 – 0.27 | 810 |
| cropland FPAR z, season | 12 | −0.15 | −0.22 – −0.08 | 822 |
| state cereal production anomaly | 6, 9 | −0.12 | about −0.18 – −0.05 | 824 |

**Does the crop mask help?** `art_model_d_mask_comparison` compares each all-land variable with its cropland
counterpart **on the same locality-rounds** and bootstraps the difference in |ρ| (500 resamples):

* NDVI vs cropland FPAR (monthly and season, 10 comparisons): no detectable difference in 9; all-land NDVI is
  slightly stronger at lag 3.
* 3-month rainfall vs SPI-3 over cropland: cropland stronger at lags 1 and 6 (gain +0.18 and +0.20), all-land
  stronger at lag 9, no difference at 3 and 12.

The mask does not turn environment into a strong predictor. Correlations stay weak and change sign across lags, so
the cropland rainfall signal is as hard to interpret as the all-land one. The production anomaly has the expected
sign (worse harvest, then rising Phase 3+ share), but it is weak and measured only at state level. 25 more correlations
were tested, so some nominally significant results are expected by chance.

**Limitations.** The ASAP crop mask is static (2023) and does not track fields abandoned or newly opened in the war.
Production is a state figure applied to every locality in the state. No open locality-level production series exists.
