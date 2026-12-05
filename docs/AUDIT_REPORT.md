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
* a 12-page web app in light and dark themes, in English and Arabic;
* 86 backend tests and 50 browser tests, all passing (1 PostgreSQL test written but skipped; see §8).

The headline modelling result is negative and is reported as such. **No THARA model forecasts the IPC Phase 3+ share
better than persistence** (the last published IPC result), and **IPC's own projections beat every THARA model**.
The Bayesian model adds value only as an early-warning *ranking* of threshold exceedance: fewer missed localities,
more false alarms. Even there it misses about one in three Phase 4+ threshold crossings. A second pass on the
limitations (§8) added spatially structured shocks to that model: point error fell by 30%, which is still worse than persistence. It also made state-level
uncertainty honest, and showed that the rainfall and drought effects reported earlier do not survive spatial
adjustment.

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
| Model B (Bayesian hierarchical, Gibbs) | ✅ | v1.1 with spatial round shocks; 4 chains, R-hat ≤ 1.01, status `candidate` |
| Model C (spatial) | ✅ | global Moran's I and local LISA (conditional permutation, FDR q-values) |
| Model D (environmental stress, lags) | ✅ | associations weak |
| Model E (prices) | ✅ | naive primary except millet (SARIMA); conformal intervals; composition-adjusted index; reporting-gap analysis |
| Model F (displacement / vulnerability) | ✅ descriptive | no predictive association found |
| Model G (allocation LP) | ✅ hypothetical | efficiency and max-min equity, duals, sensitivity |
| Model H (scenario Monte Carlo) | ✅ hypothetical | propagates only estimated relationships |
| Rolling-origin + spatial (leave-one-state-out) validation, baselines, false-negative reporting | ✅ | |
| Model registry (versions, seeds, snapshots, hyperparameters, evaluations, predictions) | ✅ | |
| Pipeline CLI, update-policy scheduling, justified retraining | ✅ | daily schedule, single-instance lock, retry with backoff, status in `/health` |
| FastAPI `/api/v1` with pagination and filters, OpenAPI docs | ✅ | optional shared API key, POST rate limit, CORS allow-list |
| React + TS + Vite frontend, MapLibre, ECharts, 12 pages, light/dark | ✅ | offline map (no basemap tiles) |
| Demo dataset | ✅ | static snapshot of real API responses (`python -m thara.demo`), labelled in the UI |
| Docker Compose + Dockerfiles | ⚠️ written, **untested** | Docker not available in the build environment |
| PostGIS export | ⚠️ written, **untested** | degrades without PostGIS, verifies row counts; test written but not run (§8) |
| Documentation (install, data, API, models, ethics, this report) | ✅ | |
| Arabic interface (right-to-left) | ✅ | all 12 pages; gazetteer place names; registry text stays English (§9) |
| Tests | ✅ | pytest 86 passed, 1 skipped; Playwright 50 passed (12 pages × 2 themes, 12 pages in Arabic, interactions) |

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
| `acled_events` | myACLED account + terms (`ACLED_EMAIL`, `ACLED_PASSWORD`; OAuth since 2025) |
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
| B Phase 3+ (v1.1) | MAE | 0.119 (v1.0: 0.169) | 0.095 | **worse** (bias +0.06) |
| B Phase 3+ ≥ 20% | FNR / recall / precision / AUC | 0.009 / 0.991 / 0.946 / 0.911 | 0.062 / 0.938 / 0.965 / 0.704 | fewer misses |
| B Phase 4+ (v1.1) | MAE | 0.070 (v1.0: 0.096) | 0.059 | **worse** |
| B Phase 4+ ≥ 20% | FNR / recall / precision / Brier | 0.327 / 0.673 / 0.493 / 0.158 | 0.486 / 0.514 / 0.605 / 0.192 | fewer misses, more false alarms |
| B 90% intervals | coverage (locality / state totals) | P3+ 0.97 / 1.00; P4+ 0.80 / 0.94 | nominal 0.90 | P3+ conservative; P4+ localities slightly narrow |
| E sorghum | RMSE(log), h 1–6 | naive 0.363 | – | naive primary |
| E 80% intervals | coverage, model → conformal | sorghum 0.65 → 0.81; millet 0.71 → 0.89; wheat 0.87 → 0.82 | nominal 0.80 | calibrated, about 1.5–2× wider |
| E millet | RMSE(log) | SARIMA 0.286 | naive 0.296 | small gain |
| E wheat flour | RMSE(log) | naive 0.217 | – | naive primary |
| C | Moran's I (level / change) | 0.35–0.66 / 0.13–0.46 | p ≤ 0.004 | strong clustering |
| C LISA, latest round | localities significant, p < 0.05 / FDR | level 79 / 48; change 28 / **0** | ~9 expected by chance | level clusters robust; change clusters not |
| D | max \|ρ\| lag correlation | 0.26 | – | weak, inconsistent signs |
| F | Spearman(IDP share, ΔPhase 3+) | −0.015 (p = 0.72) | – | no association |

Model B v1.1 convergence: 4 chains, max split R-hat 1.010, min ESS 521 (missing-markets flag), max Geweke |z| 3.2
(one chain, μ; 88 tests). Slower mixing than v1.0 (R-hat 1.002, ESS ≥ 2,041); adequate, documented.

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

Updated after the second pass (§8). Items marked *(addressed)* were changed in code; the rest remain.

* **Data volume.** Six IPC rounds cannot identify seasonality or the temporal effect of drivers; covariate
  effects are learned mostly across space. All models are `experimental`.
* **No current nutrition survey, no subnational mortality, no household consumption data.** Only a 2018 pre-war
  survey baseline, planning caseloads and national modelled mortality rates are held (§10). THARA therefore cannot
  speak to famine classification at all, by design and by data.
* **Weak driver evidence**, now weaker. With spatial shocks modelled, only conflict and the neighbour gap have
  intervals that exclude zero; rainfall, drought, prices and displacement do not. A price or rainfall scenario
  therefore has an interval that includes no effect, and the UI shows this.
* **Spatial structure in Model B residuals** *(addressed, partly)*. v1.1 adds a per-round ICAR shock: residual
  Moran's I fell from 0.50 to 0.34 (persistence 0.29). The new round's spatial shock is unpredictable by
  construction, so clustering of the *next* round's surprises remains.
* **Prediction intervals** *(addressed)*. Model B state totals 0.70 → 1.00 coverage; Phase 3+ locality intervals are now
  conservative (0.97) and Phase 4+ slightly narrow (0.80). Price intervals are conformal and near nominal, but wide.
* **Market selection bias** *(quantified; partly addressed)*. Gaps coincide with higher local conflict (+27%
  sorghum). Price effects at re-entry are not distinguishable from zero. A composition-adjusted index is shown
  next to the median and differs materially from it (+156% vs +322% year-on-year). Silent markets still
  cannot be observed.
* **Uneven DTM coverage.** DTM operations overlap and are never summed.
* **Optimisation is a stylised exercise** with assumed costs and a single hypothetical hub. It is not logistics planning.
* **Infrastructure.** The API now has optional key authentication and a POST rate limit *(addressed)*: one shared key, not
  user management. Docker Compose has never been built or run, and the PostgreSQL/PostGIS export has never been
  executed (§8).
* **Scheduler** *(addressed)*. Daily schedule, lock, retry and status are implemented; it is still a single process,
  not a distributed job system.
* **Crop masks and subnational production** *(addressed, §10)*: JRC ASAP crop-masked statistics; FEWS NET state
  production. Production remains state-level only, and the crop mask is static.
* **Model selection optimism.** Model B v1.1 and the conformal price intervals were chosen on the same validation
  folds on which they are reported. No untouched hold-out round exists yet; the next IPC round is the first true test.
* **Signed URLs in manifests** *(addressed)*. AWS access-key IDs are now redacted too (16 manifests; logged). No
  signed tokens were found in stored dataset descriptions; the earlier note about them was based on manifests.

## 7. How to verify

```bash
cd backend && python -m pytest                      # 106 passed, 1 skipped (PostgreSQL test needs pgserver)
python -m thara.reports                             # regenerates docs/generated/*
cd ../frontend && npx playwright test               # 54 passed (API on :8000, Vite on :5173)
```

## 8. Second pass: work on the limitations (2026-12-04)

| Limitation | Change | Evidence |
|---|---|---|
| Spatial structure in Model B residuals | Model B v1.1: ICAR round shock (BYM-type), exact block Gibbs in the ICAR eigenbasis; new field drawn for forecasts | Pooled over 3 folds, P3+: MAE 0.169 → 0.119; bias +0.10 → +0.06; residual Moran's I 0.50 → 0.34; state-total coverage 0.70 → 1.00; AUC 0.87 → 0.91. Still worse than persistence (0.095) on MAE. |
| Interval under-coverage | Model B as above; Model E sequential conformal intervals | Coverage table in §4 |
| No local spatial statistics | LISA with conditional permutation and Benjamini–Hochberg q-values; two map layers that show the multiple-testing count | `art_model_c_lisa`; latest change clusters: 28 at p < 0.05, 0 after FDR |
| Market selection bias | Reporting-gap analysis vs. local conflict; re-entry jump; composition-adjusted (market fixed effects) index on the Markets page | `art_model_e_selection_bias`, `art_model_e_reporting_gaps` |
| No API authentication | `THARA_API_KEY` (X-API-Key / Bearer, constant-time), POST rate limit, CORS allow-list; key injected server-side by the Vite proxy and nginx template | 3 API tests |
| Simple scheduler loop | Lock shared by every writing command, daily time, exponential backoff, SIGTERM, status file, `/health` | 4 unit tests |
| PostGIS export untested | Export degrades without PostGIS, verifies row counts, `--require-postgis`; test against an embedded PostgreSQL 16 | **Not run**: starting the embedded server was not permitted in this session. The test is skipped unless `pgserver` is installed. |
| Model versions overwrote each other | Superseded versions and their evaluations are archived to `*_history` tables | Model B and E v1.0 archived |
| Scenario engine refitted Model B on first use | Published posterior saved and reused | Simulation about 1 s; same posterior as the forecasts |

**Bugs found while doing this**:
* the LISA map layer briefly returned two `value` columns, which silently dropped one (fixed, with a regression test);
* the chain-linked price index drifted (replaced by the fixed-effects index);
* pandas 3 `stack()` keeps NaN, which first produced an all-missing index;
* multi-threaded BLAS made the spatial sampler about 20× slower (now pinned to one thread inside the sampler);
* the Model B docstring and docs misquoted a no-offset MAE and the logit clip (0.025, not 0.005).

**Still not done:** Docker build, PostgreSQL/PostGIS execution, crop masks, subnational production, nutrition and
mortality data (unavailable openly).

## 9. Arabic interface (2026-12-05)

* **Scope.** Every page, the map legends and notes, chart axes and tooltips (ECharts Arabic locale), tables,
  disclaimers and the methodology page are available in Arabic, laid out right to left. A header button switches
  language; the choice is stored in the browser.
* **Place names** come from `name_ar` in the OCHA COD-AB gazetteer (every state and all 189 localities). The 19 WFP
  market towns, which are not administrative units, use a fixed glossary.
* **Kept in English, with a note:** dataset descriptions, licences, quality-check details, feature definitions and
  model identifiers. These come from the registries and are the audit record; translating them by hand would
  create a second, unaudited copy.
* **Terminology.** IPC phase names used: الحد الأدنى، الضغط، الأزمة، الطوارئ، المجاعة;
  for the household scale, Phase 5 is الكارثة. The famine disclaimer and the "model estimate, not an IPC classification" labels
  are translated in full; no Arabic wording calls a model output a classification.
* **Bidirectional text.** Numbers inside Arabic sentences are wrapped in left-to-right isolates, so dates
  ("2026-02-01"), ranges ("0.2–0.4") and thresholds ("≥ 20%") keep their order. Digits stay Western. Charts and
  the map keep time and longitude running left to right.
* **Checks.** `npm run check:i18n` (592 interface strings, 0 missing) and `e2e/arabic.spec.ts` (18 tests,
  including a check that no page requests a missing translation). The static demo includes the gazetteer.
* **Not done.** The Arabic text has not been reviewed by a native Sudanese Arabic speaker or an IPC practitioner;
  it should be before the interface is shown to Arabic-speaking users. Generated reports (`docs/generated/`) and
  API error messages remain English only.

## 10. Data gaps: crop masks, subnational production, nutrition, mortality (2026-12-05)

Four new open datasets (27 datasets in all; no login needed for any of them):

| Gap | Source | What THARA now holds | What remains missing |
|---|---|---|---|
| Crop masks | JRC ASAP (`asap_cropland_sdn`) | Dekadal FPAR z-scores, rainfall, SPI-3 and water-satisfaction averaged **over cropland** (and FPAR over rangeland), 2000–Nov 2026; cropland-weighted to 187 localities (2 have no cropland in the mask). 187/189 localities lie ≥ 80% inside one ASAP unit. Map layer *Cropland vegetation*. | The mask is static (2023). No raster processing in THARA. |
| Subnational production | FEWS NET Data Warehouse (`fewsnet_crop_production_sdn`; Ministry of Agriculture / FAO CFSAM) | Area, production and yield by crop and season, 18 states, 2013–2025 on current p-codes; 11,636 older rows kept under their historical state names. Sorghum + millet anomaly vs. the previous 5 years: in the latest season, 2025, the median state is 43% below its 5-year mean. | Locality-level production does not exist openly. |
| Nutrition | S3M II 2018 (`s3m_ii_sdn_2018`, measured, 95% intervals); Nutrition Cluster caseloads (`unicef_gam_caseload_sdn`, 2022 and 2025) | Wasting, severe wasting, MUAC, oedema, stunting, underweight for 185 localities and 18 states (all 180 survey localities matched; 39 through a documented manual crosswalk). Locality wasting ranges 3.0–45.3%, median 11.8%. U5 GAM caseloads: 3.03 M (2022), 3.21 M (2025). Map layer *Child wasting, 2018*; nutrition card in the locality panel. | No survey after the April 2023 war is openly available. IPC acute-malnutrition analyses need the IPC API key. |
| Mortality | World Bank WDI (UN IGME / UN WPP) | National under-5 (61.6 per 1,000), infant (42.9) and crude death (6.3 per 1,000) rates, to 2024. All are modelled estimates. | **No open subnational mortality data exist.** THARA makes no mortality estimates. |

**Effect on the models.**
* Features: version 1.1.0 adds 8 columns. The 25 original columns are numerically identical over all
  27,027 locality-months.
* Models A, B and E were not retrained, because no new IPC round arrived and model inputs are listed by domain. Their
  evaluations (1,098 rows) and predictions (1,129) are identical to the previous run; so are Models C and F.
* Model D v1.1.0 adds 25 lag correlations and a same-rows crop-mask comparison. The mask makes no detectable
  difference for vegetation. For rainfall the result is mixed: cropland is stronger at lags 1 and 6 and weaker at
  lag 9. Details are in [models/model_d_environment.md](models/model_d_environment.md).

**Credentials.** ACLED retired access keys in 2025. The connector now uses OAuth: `ACLED_EMAIL` + `ACLED_PASSWORD`
are exchanged for a token held in memory. Sign-up links for IPC, ACLED and NASA Earthdata are given in
[DATA.md](DATA.md#credentials) and `.env.example`.

**Tests.** 20 new backend tests:
* 9 unit tests;
* 6 data-integrity tests (caseloads labelled as planning figures, S3M estimates inside their intervals, only
  current boundary sets carry p-codes, unreported crop statistics stay missing, cropland variables are labelled
  satellite estimates, the production feature is never used before publication);
* 5 API tests.

There are also 4 new browser tests, including one in Arabic.

**Fixed along the way.** The Famine-risk and Methodology pages said "THARA has no nutrition or mortality data".
They now say what is and is not held.

**Not verified.** The new Arabic strings (74) have not been reviewed by a native speaker.
