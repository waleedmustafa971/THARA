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
| `hapi_refugees` | UNHCR via HAPI | Refugees and asylum seekers hosted in / originating from Sudan | country | CC BY-IGO | 90 d | retrieved |
| `hapi_humanitarian_needs` | OCHA via HAPI | People in need (HNO) by sector | locality | various | 90 d | retrieved |
| `hapi_national_risk` | INFORM via HAPI | National risk index | country | INFORM | 180 d | retrieved |
| `hapi_poverty` | OPHI via HAPI | Multidimensional poverty | state | OPHI | 365 d | retrieved |
| `cod_ab_sdn` | OCHA COD-AB | Admin boundaries (country, 18 states + Abyei, 189 localities) | – | CC BY-IGO | 90 d | retrieved |
| `cod_ps_sdn` | OCHA COD-PS | Baseline population by locality | locality | CC BY | 180 d | retrieved |
| `faostat_qcl_sdn`, `faostat_bulk_qcl` | FAO | Crop and livestock production (former Sudan to 2011; Sudan from 2012) | country | CC BY-IGO | 180 d | retrieved |
| `faostat_fs_sdn` | FAO | Food security suite indicators | country | CC BY-IGO | 180 d | retrieved |
| `wb_wdi_sdn` | World Bank | WDI macro indicators (inflation, exchange rate, GDP, …) | country | CC BY 4.0 | 90 d | retrieved |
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
| IPC API | `IPC_API_KEY` | request from IPC (ipcinfo.org) |
| ACLED API | `ACLED_EMAIL`, `ACLED_API_KEY` | register at acleddata.com and accept the EULA. Event coordinates are aggregated to locality-month **before storage** and never exposed. |
| NASA IMERG | `EARTHDATA_TOKEN` | NASA Earthdata login |
| HDX HAPI | `HDX_HAPI_APP_IDENTIFIER` (optional) | base64 of `app_name:contact`; public HAPI endpoints work without it |

THARA never bypasses access restrictions. Without credentials, a connector records
`credentials_required` in the quality report and is skipped.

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

Each of the 1,384,549 observations carries:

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
* **One explicit exception: event counts.** Inside ACLED's coverage window, a locality-month with no recorded event is
  0 events, because ACLED records events rather than reporting periods. Outside that window, conflict features stay missing.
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
