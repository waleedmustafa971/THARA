# Installation and operation

## Requirements

* Python 3.12 (tested on Windows 11 with CPython 3.12; dependencies pinned in `backend/requirements.txt`)
* Node.js ≥ 20 (tested with Node 24) for the frontend
* ~300 MB of disk for raw snapshots, the processed layer and the DuckDB file
* Internet access to public endpoints (HDX, HDX HAPI, WFP/HDX, FAOSTAT, World Bank, FEWS NET)

## Backend

```bash
python -m venv .venv
.venv/Scripts/activate              # Linux/macOS: source .venv/bin/activate
pip install -r backend/requirements.txt
cd backend
```

### Configuration

Copy `.env.example` to `.env` in the repository root (optional). Every setting has a
default. Credentials are read **only** from environment variables and are never written
to the database, the raw-layer manifests or the logs.

| Variable | Default | Purpose |
|---|---|---|
| `THARA_DATA_DIR` | `./data` | raw / processed / analytical layers |
| `THARA_DUCKDB_PATH` | `./data/thara.duckdb` | analytical database |
| `THARA_HTTP_TIMEOUT` | `180` | seconds per request |
| `THARA_MIN_REQUEST_INTERVAL` | `1.0` | minimum seconds between requests to one host (polite crawling) |
| `THARA_POSTGRES_DSN` | – | target of the optional PostGIS export |
| `IPC_API_KEY`, `ACLED_EMAIL`, `ACLED_API_KEY`, `EARTHDATA_TOKEN`, `HDX_HAPI_APP_IDENTIFIER` | – | optional connectors (see [DATA.md](DATA.md#credentials)) |

### Pipeline

```bash
python -m thara.pipeline.run all              # full run (skips datasets whose update policy has not elapsed)
python -m thara.pipeline.run ingest --datasets ipc_sdn wfp_food_prices_sdn [--force]
python -m thara.pipeline.run check            # report-only: which datasets are due
python -m thara.pipeline.run normalize        # raw → observations
python -m thara.pipeline.run features         # locality-month features, IPC targets, panel
python -m thara.pipeline.run models [--force-retrain]
python -m thara.pipeline.run quality          # validation checks + coverage
python -m thara.pipeline.run discover         # list Sudan datasets on HDX (metadata only)
python -m thara.pipeline.run schedule         # long-running: run `all` every 24 h
python -m thara.reports                       # regenerate docs/generated/*.md from the DB
```

**Update policy.** Each dataset has an `update_policy_days`, from 10 days (WFP
rainfall/NDVI dekadal) to 365 days (poverty). `all` only downloads datasets whose
policy has elapsed. When the content hash is unchanged, no new snapshot is created.

**Retraining policy.** Models retrain only when (a) a new IPC analysis round appears in
the targets, (b) model inputs changed and the last training is ≥ 30 days old, or
(c) `--force-retrain` is given. The decision and its reason are written to `audit_log`
(`action='pipeline_state'`).

A first full run takes about 15 minutes, of which roughly 4 are model training (the Bayesian model
runs 4 chains × 12 000 sweeps, plus rolling-origin refits and prior-sensitivity variants).

### API

```bash
uvicorn thara.api.main:app --host 127.0.0.1 --port 8000
```

Interactive OpenAPI docs are served at `/docs` and the schema at `/openapi.json`. See [API.md](API.md).

### PostGIS mirror (optional)

DuckDB is the system of record. To mirror its tables into PostgreSQL/PostGIS
(schema `thara`, with a `geom` MultiPolygon column and a GiST index on `geo_units`):

```bash
pip install "psycopg[binary]>=3.2"
THARA_POSTGRES_DSN=postgresql://thara:thara@localhost:5432/thara python -m thara.storage.postgis_export
```

> Not executed during development: no PostgreSQL server was available. See the audit report.

## Frontend

```bash
cd frontend
npm ci
npm run dev                          # http://localhost:5173, proxies /api to THARA_API or http://127.0.0.1:8000
npm run build                        # production bundle in dist/
```

Static demo build (no backend needed):

```bash
cd backend && python -m thara.demo                # writes frontend/public/demo/*.json (~46 MB, real API responses)
cd ../frontend && VITE_DEMO=1 npx vite build --outDir dist-demo
```

## Docker

`docker-compose.yml` defines `postgis`, `api`, `web` (nginx serving the SPA and proxying
`/api`), and the job services `pipeline`, `scheduler` and `pipeline-export` (profile `jobs`).

```bash
docker compose --profile jobs run --rm pipeline all
docker compose up -d api web          # http://localhost:8080
docker compose --profile jobs up -d scheduler
```

> The compose file and Dockerfiles were written but **not built or run**, because Docker was not
> available in the development environment. Treat them as untested.

## Tests

```bash
cd backend && python -m pytest                  # 75 tests: units, models, data integrity, API contract
# integrity/API tests skip automatically when data/thara.duckdb does not exist

cd frontend
npx playwright install chromium
npx playwright test                             # needs API on :8000 and Vite on :5173
THARA_E2E_START=1 npx playwright test           # or let Playwright start Vite itself
THARA_BASE_URL=http://localhost:4173 npx playwright test -g "light theme"   # run against a demo/preview build
```

The Playwright suite opens all 12 pages in both themes. It fails on any console error, page
error or failed API call. It also checks the model disclaimers, the "No data — not zero" map
legend, the region panel, a scenario simulation, an optimisation solve and the theme toggle.
