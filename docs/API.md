# THARA REST API (`/api/v1`)

FastAPI app at `backend/thara/api/main.py`. Interactive docs are at `/docs` (Swagger UI) and `/redoc`,
and the machine-readable schema is at `/openapi.json`. All responses are JSON. Dates are ISO `YYYY-MM-DD`.

## Access control (optional)

| Variable | Effect |
|---|---|
| `THARA_API_KEY` | When set, every `/api/v1/*` route except `/api/v1/health` requires `X-API-Key: <key>` (or `Authorization: Bearer <key>`); otherwise `401`. Compared in constant time, never logged. Unset = open API (local use). |
| `THARA_POST_RATE_LIMIT` | POST requests per client per 60 s (default 20; `0` disables). Excess → `429` with `Retry-After`. |
| `THARA_CORS_ORIGINS` | Comma-separated browser origins allowed cross-origin (default: local dev origins only). |

The bundled UI is same-origin. The Vite dev proxy and the nginx container add the key **server-side**
(from `THARA_API_KEY` in their environment), so it never appears in browser code. This is one shared key
for a trusted deployment behind TLS, not user management. The compose file still binds to `127.0.0.1`.
The two POST endpoints write to `audit_log`.

`/api/v1/health` also reports the pipeline status (`state`, `last_success`, `consecutive_failures`,
`last_error` as an exception class only, `next_run`).

## Labelling contract

* Every observation carries `data_nature` and `missingness_status` (see [DATA.md](DATA.md)).
* Every response containing model output (`model_estimate`, `model_forecast`) includes a `disclaimer`
  field. It states that these are not IPC classifications and that THARA does not declare famine.
* Scenario and optimisation responses are `hypothetical_scenario` and echo every assumption used.
* Missing values are `null`, never `0`.

## Pagination and filters

`/observations` and `/food-security/observations` are paginated:

```
GET /api/v1/observations?indicator=ipc_phase3plus_share&geo_id=SD02114&limit=100&offset=0
→ {"total": 21, "limit": 100, "offset": 0, "items": [...]}
```

`limit` is capped at 5,000 (`/observations`) or 10,000 (`/food-security/observations`). Larger values return 422.
Order is deterministic (date descending, then id), so consecutive pages never overlap.

## Endpoints

| Method | Path | Parameters | Returns |
|---|---|---|---|
| GET | `/health` | – | status, processing and feature versions |
| GET | `/overview` | – | headline official IPC figures, latest round, coverage, freshness |
| GET | `/geography/geojson` | `level` 0–2 | GeoJSON FeatureCollection (COD-AB) |
| GET | `/geography/states` | – | level-1 units |
| GET | `/geography/localities` | `state` | level-2 units with population |
| GET | `/observations` | `indicator`, `dataset_id`, `geo_id`, `level`, `date_from`, `date_to`, `data_nature`, `limit`, `offset` | paginated observations with full provenance |
| GET | `/indicators` | `domain` | indicator catalogue (481) |
| GET | `/food-security/observations` | `level` (adm1, adm2, ipc_area), `analysis`, `validity`, `source`, `limit`, `offset` | IPC/FEWS NET rows |
| GET | `/food-security/analyses` | – | available IPC analyses and validity periods |
| GET | `/food-security/forecasts` | – | Model A predictions (`model_forecast`) + disclaimer |
| GET | `/famine-risk/estimates` | – | Model B probabilities, intervals, completeness + interpretation text |
| GET | `/agriculture/stress` | `geo_id`, `month` | Model D environmental stress index |
| GET | `/markets/prices` | `commodity`, `pricetype`, `market_id` | price series, indicators, Model E forecasts and backtest |
| GET | `/displacement` | `geo_id` | IDP figures by operation, refugees, Model F index |
| GET | `/health-access` | – | Model I warning signals per locality, localities with no organisation reporting (3W), reported attacks on health care and aid workers, appeal funding coverage |
| GET | `/map/layers` | – | layer catalogue with `data_nature` |
| GET | `/map/layer/{layer}` | `ipc_official`, `ipc_phase3plus`, `model_risk`, `model_phase4`, `env_stress`, `rainfall`, `prices`, `displacement`, `crop_vegetation`, `wasting_2018`, `verified_incidents`, `access_watch`, `hospital_access`, `partners_change`, `population_ratio`, `lisa_level`, `lisa_change`, `coverage` | values by p-code + period + disclaimer |
| GET | `/regions/{geo_id}` | – | locality profile: coverage, official phase, history, model estimates, drivers, sources |
| GET | `/models` | – | model registry |
| GET | `/models/{model_id}/evaluation` | – | per-fold and pooled metrics, calibration, artefacts |
| GET | `/models/comparison/food-security` | – | Model A/B vs baselines incl. same-subset IPC projection benchmark |
| GET | `/models/comparison/prices` | – | Model E backtests vs naive |
| GET | `/features` | – | feature definitions and domains |
| GET | `/data-sources` | – | dataset catalogue with status, licence, freshness |
| GET | `/data-sources/{dataset_id}/provenance` | – | snapshots, files, SHA-256, URLs, ingestion runs |
| GET | `/data-quality` | – | validation checks + per-locality observation status |
| GET | `/audit-log` | `limit` ≤ 1000 | pipeline decisions, runs, scenario/optimisation requests |
| POST | `/scenarios/simulate` | body below | Model H Monte Carlo result |
| GET | `/scenarios` | – | stored scenario definitions |
| POST | `/optimization/run` | body below | Model G allocation, duals, sensitivity |

### `POST /scenarios/simulate`

```json
{ "name": "dry season + price shock",
  "price_change_pct": 50, "rainfall_change_pct": -30, "ndvi_change_pct": 0,
  "displacement_change_pct": 20, "conflict_change_pct": 0,
  "assistance_coverage_pct": 0, "assistance_effect_pct": 0,
  "geo_ids": null }
```

Bounds: prices −90…500, rainfall/NDVI −100…200, displacement/conflict −100…1000, assistance 0…100.
`assistance_*` are labelled **assumptions**, applied after the model, and reported separately.

### `POST /optimization/run`

```json
{ "budget_usd": 50000000, "ration_cost_usd_per_person": 25, "transport_cost_usd_per_person_per_100km": 1.5,
  "default_accessible_fraction": 1.0, "accessible_fraction_overrides": {"SD02114": 0.3},
  "min_coverage_floor": 0.0, "severity_weights": {"phase3": 1, "phase4": 2, "phase5": 4},
  "objective": "efficiency", "need_source": "ipc_latest_current", "hubs": null }
```

`objective` is `efficiency` or `equity` (max-min coverage). `need_source` is `ipc_latest_current` or `ipc_latest_projection`.
The default hub is a single hypothetical point at Port Sudan. No real logistics data is used.
