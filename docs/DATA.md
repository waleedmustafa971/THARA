# Data

Every number in THARA comes from a downloaded public file or API response held in
the raw layer. Nothing is synthesised. The live inventory (sizes, hashes, URLs,
observation periods) is regenerated from the database in
[generated/data_inventory.md](generated/data_inventory.md).

## Sources and datasets

| Dataset | Provider | Content | Level | Licence | Update policy | Status |
|---|---|---|---|---|---|---|
| `ipc_sdn` | IPC via HDX | IPC acute food insecurity: population per phase, current and projections, 2021–2026 rounds, plus area GeoJSON | IPC area, state | CC0 | 14 d | retrieved |
| `hapi_food_security` | OCHA HDX HAPI | IPC in HAPI form; used as the **authoritative IPC-area → p-code crosswalk** | locality | CC0 | 14 d | retrieved (crosswalk only) |
| `fewsnet_ipc_sdn` | FEWS NET | IPC-compatible area phases (assessment and projection) | FEWS NET unit | CC BY | 30 d | retrieved |
| `wfp_food_prices_sdn` | WFP VAM via HDX | Market prices (retail/wholesale), SDG and USD | market (point → locality) | CC BY-IGO | 30 d | retrieved |
| `wfp_rainfall_sdn` | WFP / CHIRPS | Dekadal rainfall, 1- and 3-month aggregates and anomalies per admin unit | locality, state | CC BY | 10 d | retrieved |
| `wfp_ndvi_sdn` | WFP / MODIS | Dekadal NDVI and anomaly per admin unit | locality, state | CC BY | 10 d | retrieved |
| `iom_dtm_sdn` | IOM DTM via HDX | IDP figures by receiving locality and DTM operation | locality, state | IOM terms | 30 d | retrieved |
| `hapi_idps` | OCHA HDX HAPI | IDPs (HAPI form) | locality | IOM | 30 d | retrieved, not normalised (IOM DTM file is primary) |
| `hapi_conflict_events` | ACLED via HDX HAPI | **Aggregated** monthly events and fatalities by locality and event type | locality-month | ACLED terms (aggregates) | 14 d | retrieved |
| `sudan_shahid_verified` | Sudan Shahid (C4ADS, CIR, Sudan Human Rights Hub) | Incidents documented by verified photos, videos, satellite images and partner reports, **counted** per locality-month and source; the map's ACLED rows are dropped | locality-month | no licence stated; attribution | 14 d | retrieved |
| `insecurity_insight_sdn` | Insecurity Insight via HDX | Reported attacks on health care, aid workers, water and food systems, **counted** per state-month (the provider censors coordinates) | state-month | CC BY-SA | 30 d | retrieved |
| `ocha_3w_sdn` | OCHA Sudan via HDX | Monthly 3W: number of organisations reporting activities per locality and cluster group (health, WASH, nutrition, food security), 2024-01 → | locality-month | CC BY 4.0 | 30 d | retrieved |
| `heigit_health_access_sdn` | HeiGIT via HDX | Share of population within 30/60/120 min drive of a hospital or primary health care facility, computed by HeiGIT from OpenStreetMap; THARA stores only the locality shares | locality | CC BY-SA | 180 d | retrieved |
| `hapi_funding_sdn` | OCHA FTS via HDX HAPI | Humanitarian appeal requirements, funding and coverage by year | country-year | CC BY-IGO | 30 d | retrieved |
| `worldpop_sdn` | WorldPop R2025A via HDX | Constrained 1 km population counts 2015–2030, summed per locality (zonal sum); a second, modelled population baseline next to COD-PS | locality-year | CC BY 4.0 | 365 d | retrieved |
| `hapi_refugees` | UNHCR via HAPI | Refugees and asylum seekers hosted in / originating from Sudan | country | CC BY-IGO | 90 d | retrieved |
| `hapi_humanitarian_needs` | OCHA via HAPI | People in need (HNO) by sector | locality | various | 90 d | retrieved |
| `hapi_national_risk` | INFORM via HAPI | National risk index | country | INFORM | 180 d | retrieved |
| `hapi_poverty` | OPHI via HAPI | Multidimensional poverty | state | OPHI | 365 d | retrieved |
| `cod_ab_sdn` | OCHA COD-AB | Admin boundaries (country, 18 states + Abyei, 189 localities) | – | CC BY-IGO | 90 d | retrieved |
| `cod_ps_sdn` | OCHA COD-PS | Baseline population by locality | locality | CC BY | 180 d | retrieved |
| `faostat_qcl_sdn`, `faostat_bulk_qcl` | FAO | Crop and livestock production (former Sudan to 2011; Sudan from 2012) | country | CC BY-IGO | 180 d | retrieved |
| `faostat_fs_sdn` | FAO | Food security suite indicators | country | CC BY-IGO | 180 d | retrieved |
| `wb_wdi_sdn` | World Bank | WDI macro indicators (inflation, exchange rate, GDP, …) and modelled under-5, infant and crude mortality rates | country | CC BY 4.0 | 90 d | retrieved |
| `asap_cropland_sdn` | JRC ASAP | 10-day vegetation (FPAR z-scores), rainfall, SPI-3 and crop water-satisfaction **averaged over the ASAP crop mask** (and FPAR over the rangeland mask), plus cropland/rangeland area per unit | ASAP unit → locality (area overlap) | © EU, reuse with attribution | 10 d | retrieved |
| `fewsnet_crop_production_sdn` | FEWS NET FDW (Ministry of Agriculture and Forestry; FAO CFSAM) | Area planted/harvested, production and yield by crop, production system and season, 1975–2025 | state | CC BY | 90 d | retrieved |
| `unicef_gam_caseload_sdn` | UNICEF / Nutrition Cluster via HDX | Under-5 GAM, SAM and MAM **planning caseloads**, 2022 and 2025 | locality | CC BY | 180 d | retrieved |
| `s3m_ii_sdn_2018` | Federal Ministry of Health / UNICEF via HDX | S3M II survey 2018: wasting, severe wasting, MUAC, oedema, stunting, underweight, carer MUAC, with 95% intervals | locality (2018 list), state | CC0 | 10 y | retrieved |
| `ipc_api` | IPC | IPC API | – | IPC terms | – | **optional, needs `IPC_API_KEY`** |
| `acled_events` | ACLED | Event-level data | – | ACLED EULA | – | **optional, needs registration** |
| `nasa_imerg` | NASA GES DISC | IMERG precipitation | – | NASA open | – | **optional, needs `EARTHDATA_TOKEN`** |
| `chirps_monthly_africa` | UCSB CHC | CHIRPS rasters | – | CC BY 4.0 | – | disabled (large rasters; WFP's CHIRPS aggregates used instead) |

OpenStreetMap is **not** ingested. THARA does not need road or facility geometry, and leaving it
out avoids publishing facility locations (see [ETHICS.md](ETHICS.md)).

## Credentials

Optional connectors are implemented and disabled by default. They activate only when
their environment variables are set. Credentials are never stored, logged or included in manifests.

| Connector | Variables | How to obtain |
|---|---|---|
| IPC API | `IPC_API_KEY` | request a key with the form at <https://www.ipcinfo.org/ipc-country-analysis/api/> (API reference: <https://docs.api.ipcinfo.org/>). The key is sent as the `key` query parameter and redacted from manifests. |
| ACLED API | `ACLED_EMAIL`, `ACLED_PASSWORD` | create a myACLED account at <https://acleddata.com/> and accept the terms of use. ACLED retired access keys in 2025: THARA exchanges the email and password for a 24-hour OAuth token (`https://acleddata.com/oauth/token`) held in memory only. Event coordinates are aggregated to locality-month **before storage** and never exposed. |
| NASA IMERG | `EARTHDATA_TOKEN` | register at <https://urs.earthdata.nasa.gov/users/new>, approve the **NASA GESDISC DATA ARCHIVE** application (Applications → Authorized Apps), then *Generate Token* in your profile. |
| HDX HAPI | `HDX_HAPI_APP_IDENTIFIER` (optional) | base64 of `app_name:contact`; public HAPI endpoints work without it |

THARA never bypasses access restrictions. Without credentials, a connector records
`credentials_required` in the quality report and is skipped.

## Crop masks, subnational production and nutrition (added 2026-12-05)

* **Crop masks.** THARA does not process rasters for this. JRC ASAP publishes, for every ASAP GAUL2 unit, 10-day
  indicator averages computed over its crop mask (v04, ~500 m area-fraction) or rangeland mask. Sudan's 188 ASAP
  units follow the COD localities closely: 187 of 189 localities lie at least 80% inside one unit. Each locality
  gets the cropland-weighted mean of the units it overlaps; it is left missing when units with data hold less than
  half of its estimated cropland. 187 localities receive crop statistics; the 2 with no cropland in the mask do not
  (rangeland statistics cover all 189). Cropland averages 24% of a locality's area. The mask is
  static (2023), so it does not track fields abandoned or opened during the war.
* **Subnational production.** FEWS NET's Data Warehouse holds the Ministry of Agriculture and FAO CFSAM state
  figures. State boundaries changed in 1994, 2005, 2012 and 2013, so only seasons reported on the current
  18-state boundary sets (2013 onwards) are attached to current p-codes; earlier rows are stored with their
  historical state names. There is no open locality-level production series.
* **Nutrition.** Two sources, kept apart: the S3M II survey (2018, measured, pre-war, with 95% intervals; 2018
  locality names matched by name) and Nutrition Cluster caseloads (2022, 2025; planning estimates, not survey
  results). THARA never divides caseloads by another population figure to make a rate.
* **Mortality.** No open locality- or state-level mortality data exist for Sudan. Only national, modelled
  annual rates (UN IGME / UN WPP via the World Bank) are stored. They cannot indicate famine-level mortality
  anywhere, and THARA makes no mortality estimates.

## Collection etiquette

* A single HTTP client with a generic User-Agent (`THARA-research-pipeline/0.1 (humanitarian food-security research)`)
  and no personal contact details. It waits at least 1 s between requests to the same host, retries at most 4 times
  with exponential back-off (2–60 s) on 429/5xx, and re-downloads only when a dataset's update policy has elapsed.
* Bulk files are downloaded rather than paging APIs where both exist.

## Data layers

```
data/raw/<dataset>/<UTC stamp>/<files> + manifest.json   immutable snapshots: URL, retrieval time, bytes, SHA-256
data/processed/<dataset>/observations.parquet            unified observation schema
data/analytical/*.parquet + thara.duckdb                 features, targets, model panel, predictions, registry
```

A new raw snapshot is written only when content hashes change. The processed and
analytical layers are fully reproducible from the raw layer.

## Unified observation schema

Each observation carries:

| Field | Meaning |
|---|---|
| `observation_id` | deterministic hash of source + indicator + geography + period + attributes |
| `source_id`, `dataset_id`, `source_url`, `retrieval_date`, `publication_date` | provenance |
| `indicator`, `unit`, `value`, `original_value`, `original_unit` | normalised and as-published values |
| `geographic_id`, `geographic_name`, `geographic_level`, `geo_match_method` | p-code and how it was matched |
| `observation_date`, `reporting_period_start`, `reporting_period_end` | timing |
| `data_nature` | see below; never mixed |
| `missingness_status` | `observed`, `missing_in_source`, `not_analysed`, `not_classified`, `partial_period` |
| `quality_score`, `confidence_level`, `processing_version`, `attributes` (JSON) | quality and context |

**data_nature values in the current database:** `official_assessment` (16,381 IPC current),
`official_projection` (39,473 IPC projections), `ipc_compatible_assessment` / `_projection`
(FEWS NET), `observed` (prices, conflict aggregates, FAO, WDI, UNHCR), `satellite_estimate`
(rainfall, NDVI), `estimate` (IOM DTM, COD-PS, FAO suite, OPHI), `planning_figure`
(HNO people in need), and `derived` (anomalies, shares computed by THARA).
Model outputs are stored separately in `model_predictions` as `model_estimate` /
`model_forecast`. Scenario outputs are `hypothetical_scenario`.

Other tables: `data_sources`, `datasets`, `ingestion_runs`, `geo_units`, `geo_aliases`,
`geo_adjacency`, `indicators` (481), `data_quality_reports`, `model_versions`,
`model_evaluations`, `model_predictions`, `scenario_definitions`, `audit_log`.

## Geography

* Hierarchy: country `SD` → 19 level-1 units (18 states + Abyei PCA) → 189 localities (COD-AB p-codes).
  Neighbour graph (`geo_adjacency`) from shared borders.
* Matching order: valid p-code → exact normalised alias within the parent state → fuzzy match within the parent
  state (score ≥ 0.86) → exact alias anywhere (only if unique) → state only → unmatched. Aliases (232) are drawn
  from COD-AB names (209), the HAPI IPC crosswalk (9) and manually curated spellings (14).
  Markets are matched by point-in-polygon. The method is stored per observation:
  90% p-code, 3.5% HAPI crosswalk, 3.4% point-in-polygon (markets), 0.9% exact alias, 0.03% fuzzy, 0.4% unmatched.
* Unmatched rows are **kept** with `geographic_level='unmatched'` and reported in quality checks, never dropped silently.
  Pre-2011 ACLED rows naming present-day South Sudan regions (7,539) are excluded and reported as such.

## Missing data policy

* **Missing is never zero.**
  * IPC units published with zero population in every phase (344 unit-periods) are stored as
    `not_analysed` with a null value. The published zero is kept in `attributes`.
  * Partially classified units (9) have shares recomputed over the classified population, with the
    published figures retained.
* No silent imputation. In model design matrices a missing feature is set to the training mean
  **and** a per-domain missingness indicator is added. Each prediction records which domains
  were available (`inputs_available`, `data_completeness`).
* **Documented incidents (Sudan Shahid) are never zero-filled.** They count footage that was found and verified, so a locality-month without one is missing, not quiet. They feed no feature or model.
* **Reported incidents (Insecurity Insight) and 3W partner counts are zero-filled only inside their coverage
  window.** Insecurity Insight records incidents, not reporting periods, so a state-month inside 2016-01 → last
  complete month with none reported is 0 *reported* incidents (under-reporting is likely, especially where access is
  lost). The 3W counts organisations that reported; a locality absent from a covered month's file has 0 organisations
  reporting, which can mean nobody is working there **or** that reports are late. Before 2024-01 partner features are missing.
* **The MSNA 2025 and 2026 household survey data are not public** (HDX lists them "on request"), so THARA has no
  locality-level WASH, health-need or household food-consumption series. This is a known gap, not an absence of need.
* **Population baselines.** COD-PS (2008 census projection) remains the denominator for every rate. WorldPop R2025A
  is stored beside it (`population_worldpop`, `worldpop_to_codps`); neither reflects displacement since April 2023.
* **One explicit exception: event counts.** Inside ACLED's coverage window, a locality-month with no recorded event is
  0 events, because ACLED records events rather than reporting periods. Outside that window, conflict features stay missing.
* **Unfinished months are excluded.** A conflict month that had not ended on the day the file was downloaded holds only
  the events recorded so far; it is dropped at normalisation (quality check `unfinished_period_excluded`) rather than
  read as a fall in conflict. It enters on the first refresh after the month ends.
* The map draws no-data areas with a hatch pattern and the legend entry "No data — not zero".
* Per-locality observation status ([generated/coverage.md](generated/coverage.md)): each domain counts as current
  if its latest observation is within its window (IPC 12, markets 3, rainfall 2, vegetation 2, conflict 2,
  displacement 4 months). Current result: **163 well observed, 25 partially observed, 1 not sufficiently observed**.

## Known data issues (recorded in `data_quality_reports`)

* The IPC Jan 2026 first projection classified only part of the population. Unprojected areas were published
  as zeros, which would have produced a false 12% national Phase 3+ share. These areas are handled as described above.
* 386 IPC unit-periods have phase shares that do not sum to 1 (IPC rounds to 5%). The tolerance is ±6 pp.
* 84 IPC state rows are published as several partitions of one unit. They are kept separate with `attributes.part`.
* Six p-codes are published as multiple polygons in WFP rainfall/NDVI. They are merged with pixel-weighted means.
* One IPC GeoJSON feature (Abyei PCA) does not match a published area.
* HAPI humanitarian-needs totals are duplicated (`category` NULL and `'total'`). One copy is kept.
