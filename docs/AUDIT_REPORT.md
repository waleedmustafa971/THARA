# THARA — final audit report

Date: 2026-12-04 · Database built from snapshots retrieved 2026-12-04 05:39–05:46 UTC · Code: this repository.

Every number below was read from the database or produced by a test run on that date. The generated tables in
[generated/](generated) are the authoritative, reproducible versions (`python -m thara.reports`).

## 1. Summary

THARA works end to end on real data:
* 19 public datasets ingested with full provenance;
* 1,384,549 normalised observations at country, state and 189-locality level;
* 8 model components with honest validation;
* a 29-endpoint REST API;
* a 12-page web app in light and dark themes;
* 75 backend tests and 30 browser tests, all passing.

The headline modelling result is negative and is reported as such. **No THARA model forecasts the IPC Phase 3+ share
better than persistence** (the last published IPC result), and **IPC's own projections beat every THARA model**.
The Bayesian model adds value only as an early-warning *ranking* of threshold exceedance: fewer missed localities,
more false alarms. Even there it misses about one in three Phase 4+ threshold crossings.

## 2. What was implemented

| Area | Status | Notes |
|---|---|---|
| Ingestion connectors (HDX, HDX HAPI, WFP, IOM DTM, FAOSTAT, World Bank, FEWS NET, COD-AB/PS) | ✅ done | polite client, update policies, immutable raw snapshots with SHA-256 manifests |
| Optional credentialed connectors (IPC API, ACLED API, NASA IMERG) | ✅ implemented, **not run** | no credentials available; disabled and documented |
| CHIRPS raster connector | ✅ implemented, disabled | WFP's CHIRPS aggregates are used instead |
| OpenStreetMap | ❌ deliberately not ingested | not needed by any model; avoids facility locations |
| Raw / processed / analytical layers | ✅ | DuckDB primary store; Parquet processed layer |
| Unified observation schema + provenance + `data_nature` + `missingness_status` | ✅ | tests enforce provenance and labels |
| Geography hierarchy, aliases, adjacency, crosswalks | ✅ | 1 / 19 / 189 units; 232 aliases; HAPI IPC crosswalk |
| Data-quality checks, freshness, per-locality observation status | ✅ | 15 checks recorded; 163 / 25 / 1 localities well / partially / not sufficiently observed |
| Model A (food-security forecasting: share, class, ordinal) | ✅ | persistence remains primary for the share |
| Model B (Bayesian hierarchical, Gibbs) | ✅ | 4 chains, R-hat 1.002, status `candidate` |
| Model C (spatial) | ✅ | Moran's I with permutation tests |
| Model D (environmental stress, lags) | ✅ | associations weak |
| Model E (prices) | ✅ | naive is primary except millet (SARIMA) |
| Model F (displacement / vulnerability) | ✅ descriptive | no predictive association found |
| Model G (allocation LP) | ✅ hypothetical | efficiency and max-min equity, duals, sensitivity |
| Model H (scenario Monte Carlo) | ✅ hypothetical | propagates only estimated relationships |
| Rolling-origin + spatial (leave-one-state-out) validation, baselines, false-negative reporting | ✅ | |
| Model registry (versions, seeds, snapshots, hyperparameters, evaluations, predictions) | ✅ | |
| Pipeline CLI, update-policy scheduling, justified retraining | ✅ | simple 24 h loop, not a cron service |
| FastAPI `/api/v1` with pagination and filters, OpenAPI docs | ✅ | no authentication: local / trusted use only |
| React + TS + Vite frontend, MapLibre, ECharts, 12 pages, light/dark | ✅ | offline map (no basemap tiles) |
| Demo dataset | ✅ | static snapshot of real API responses (`python -m thara.demo`), labelled in the UI |
| Docker Compose + Dockerfiles | ⚠️ written, **untested** | Docker not available in the build environment |
| PostGIS export | ⚠️ written, **untested** | no PostgreSQL available |
| Documentation (install, data, API, models, ethics, this report) | ✅ | |
| Tests | ✅ | pytest 75 passed; Playwright 30 passed (12 pages × 2 themes + 6 interactions) |

## 3. Datasets

**Retrieved (19, all openly licensed):** `ipc_sdn`, `hapi_food_security`, `fewsnet_ipc_sdn`, `wfp_food_prices_sdn`,
`wfp_rainfall_sdn`, `wfp_ndvi_sdn`, `iom_dtm_sdn`, `hapi_idps`, `hapi_conflict_events` (ACLED aggregates),
`hapi_refugees`, `hapi_humanitarian_needs`, `hapi_national_risk`, `hapi_poverty`, `cod_ab_sdn`, `cod_ps_sdn`,
`faostat_qcl_sdn`, `faostat_bulk_qcl`, `faostat_fs_sdn`, `wb_wdi_sdn`. That is 19 raw dataset folders and 39 files (~116 MB).
`hapi_food_security` is used only as the IPC-area → p-code crosswalk. `hapi_idps` is retrieved but not normalised,
because the IOM DTM file is primary.

**Requiring credentials (not retrieved):**

| Dataset | Requirement |
|---|---|
| `ipc_api` | `IPC_API_KEY` (on request from IPC) |
| `acled_events` | ACLED registration + EULA (`ACLED_EMAIL`, `ACLED_API_KEY`) |
| `nasa_imerg` | NASA Earthdata token (`EARTHDATA_TOKEN`) |

**Disabled by choice:** `chirps_monthly_africa` (large rasters, superseded by WFP aggregates).

**Coverage of observations:** IPC 2021-04 → 2026 projections; prices 2001 → 2026-10; rainfall 1981 → 2026-11;
NDVI 2002 → 2026-11; DTM 2010 → 2026-10; conflict aggregates 1997 → 2026-11.
In all, 16,381 official IPC assessment values and 39,473 official projection values are kept strictly separate
from 4,269 THARA-derived IPC values and from all model output.

## 4. Actual model metrics

Rolling origin by IPC round: 3 test rounds (2024-04, 2025-09, 2026-02), n = 471 locality-rounds.

| Model | Metric | Model | Baseline | Verdict |
|---|---|---|---|---|
| A share (best candidate `ridge_logit_ipc_only`) | MAE | 0.0963 | persistence 0.0946 | **worse**: persistence stays primary |
| A share, leave-one-state-out (`ridge_logit_full`) | MAE | 0.0881 | persistence 0.1023 | better, but not used for selection |
| A share vs IPC projection (same 183 rows) | MAE | best THARA 0.0824 | IPC projection **0.0237**; persistence 0.0548 | IPC far better |
| A elevated (`logistic_full`) | Brier / AUC / FNR | 0.058 / 0.889 / 0.022 | 0.087 / 0.704 / 0.062 | better (prevalence 0.94) |
| A ordinal (ordered logit) | RPS / ordinal MAE / underestimate rate | 0.061 / 0.352 / 0.093 | 0.076 / 0.304 / 0.185 | mixed |
| B Phase 3+ | MAE | 0.169 | 0.095 | **worse** (bias +0.10) |
| B Phase 3+ ≥ 20% | FNR / recall / precision / AUC | 0.011 / 0.989 / 0.944 / 0.873 | 0.062 / 0.938 / 0.965 / 0.704 | fewer misses |
| B Phase 4+ | MAE | 0.096 | 0.059 | **worse** |
| B Phase 4+ ≥ 20% | FNR / recall / precision / Brier | 0.343 / 0.657 / 0.431 / 0.191 | 0.486 / 0.514 / 0.605 / 0.192 | fewer misses, more false alarms |
| B 90% intervals | coverage | 0.82 (P3+), 0.75 (P4+) | nominal 0.90 | under-cover |
| E sorghum | RMSE(log), h 1–6 | naive 0.363 | – | naive primary |
| E millet | RMSE(log) | SARIMA 0.286 | naive 0.296 | small gain |
| E wheat flour | RMSE(log) | naive 0.217 | – | naive primary |
| C | Moran's I (level / change) | 0.35–0.66 / 0.13–0.46 | p ≤ 0.004 | strong clustering |
| D | max \|ρ\| lag correlation | 0.26 | – | weak, inconsistent signs |
| F | Spearman(IDP share, ΔPhase 3+) | −0.015 (p = 0.72) | – | no association |

Model B convergence: 4 chains, max split R-hat 1.002, min ESS 2,041, max Geweke |z| 2.7.

## 5. Problems found and fixed during the build and this audit

1. **IPC partial projections.** The Jan-2026 first projection published unprojected areas as zeros, which
   implied a national 12% Phase 3+ share. Those areas are now `not_analysed` (null), and partial units are
   re-based on the classified population.
2. **Official IPC phase attached to projection rows.** Matching is now restricted to the GeoJSON's period.
3. **Default-filling bug.** Partially specified columns were not defaulted, leaving null missingness and confidence values.
4. **Unstable API pagination.** The sort was not deterministic, so pages could overlap. A test now checks for this.
5. **Model evaluation endpoint returned 500** for analysis-only models (C, D, F). A regression test now covers it.
6. **MCMC convergence.** A single chain showed Geweke |z| ≈ 4 for the drift parameter. Fixed with 4 chains,
   split R-hat, ESS-corrected Geweke and a longer burn-in.
7. **Model B lacked a same-rows persistence comparison for thresholds.** Now stored (`art_model_b_vs_persistence`).
8. **Credential leakage paths.**
   * Download manifests recorded the final URL including query strings, and HTTP errors embedded full URLs.
   * Both are now redacted, and httpx request logging is silenced.
   * 16 existing manifests contained expired HDX→S3 presigned tokens. Their `final_url` was redacted; data files and
     hashes are unchanged, and the redaction is logged in `audit_log`.
9. **ACLED connector stored event-level rows,** contrary to its documentation. It now aggregates to admin2-month in
   memory before writing.
10. **Missing treated as zero.**
    * The scenario engine counted a locality without population as 0 people. It is now excluded and listed.
    * An unreachable zero-fill in the environmental index was removed.
11. **Chart axis bug.** The coefficient interval plots scaled the x-axis on the row index and visually flattened
    negative effects.
12. **Loading shown as "No rows."** in tables. Tables now show a loading state, which also fixed a flaky test.

## 6. Limitations

* **Data volume.** Six IPC rounds cannot identify seasonality or the temporal effect of drivers; covariate
  effects are learned mostly across space. All models are `experimental`.
* **No nutrition, mortality or household consumption data.** THARA therefore cannot speak to famine
  classification at all, by design and by data.
* **Weak driver evidence.** Price and displacement effects are indistinguishable from zero. Environmental effects are small.
  Scenario outputs for price shocks are consequently near zero, and this is shown, not hidden.
* **Spatial structure left in Model B residuals** (Moran's I ≈ 0.5). A spatial random effect (CAR/BYM) is the main
  recommended improvement.
* **Prediction intervals under-cover** (Model B, and Model E for sorghum and millet).
* **Selection bias in markets.** Besieged areas stop reporting prices.
* **Uneven DTM coverage.** DTM operations overlap and are never summed.
* **Optimisation is a stylised exercise** with assumed costs and a single hypothetical hub. It is not logistics planning.
* **Untested infrastructure.** Docker Compose and the PostGIS export were never run. The API has no authentication.
* **Not implemented:**
  * local spatial statistics (LISA);
  * crop masks for satellite indices;
  * subnational crop production;
  * a production-grade scheduler (it is a simple loop).
* HDX dataset descriptions stored verbatim can contain HDX-published links with their own (expired) signed tokens.
  These are source metadata and were left unmodified.

## 7. How to verify

```bash
cd backend && python -m pytest                      # 75 passed
python -m thara.reports                             # regenerates docs/generated/*
cd ../frontend && npx playwright test               # 30 passed (API on :8000, Vite on :5173)
```
