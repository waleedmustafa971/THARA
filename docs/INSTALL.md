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
| `THARA_API_KEY` | – | optional shared API key (see [API.md](API.md#access-control-optional)) |
| `THARA_POST_RATE_LIMIT` | `20` | POST requests per client per minute |
| `THARA_CORS_ORIGINS` | local dev origins | allowed cross-origin browser origins |
| `THARA_SCHEDULE_AT` | `03:30` | daily scheduled run, UTC |
| `THARA_RETRY_BASE_MIN` | `15` | first retry after a failed scheduled run (doubles, max 6 h) |
| `THARA_LOCK_STALE_HOURS` | `6` | age after which an abandoned pipeline lock is broken |
| `IPC_API_KEY`, `ACLED_EMAIL`, `ACLED_PASSWORD`, `EARTHDATA_TOKEN`, `HDX_HAPI_APP_IDENTIFIER` | – | optional connectors (see [DATA.md](DATA.md#credentials)) |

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
python -m thara.pipeline.run schedule         # long-running: daily at THARA_SCHEDULE_AT, retries with backoff
python -m thara.reports                       # regenerate docs/generated/*.md from the DB
```

**Scheduling and locking.** Every writing command (`all`, `ingest`, `normalize`, `features`, `models`,
`quality`) takes an exclusive lock (`data/pipeline.lock`), so a scheduled run and a manual run can never
write to DuckDB at the same time; the second one exits with "not started". A lock older than
`THARA_LOCK_STALE_HOURS` (a crashed run) is broken with a warning. `schedule` runs `all` daily at
`THARA_SCHEDULE_AT` (UTC); after a failure it retries after 15, 30, 60 … minutes (max 6 h). It stops
cleanly on SIGTERM. The outcome of every run is written to `data/pipeline_status.json` and shown by
`/api/v1/health`. Instead of `schedule` you can call `python -m thara.pipeline.run all` from cron,
systemd timers or Windows Task Scheduler: the lock and status file work the same way.

**Update policy.** Each dataset has an `update_policy_days`, from 10 days (WFP
rainfall/NDVI dekadal) to 365 days (poverty). `all` only downloads datasets whose
policy has elapsed. When the content hash is unchanged, no new snapshot is created.

**Retraining policy.** Models retrain only when (a) a new IPC analysis round appears in
the targets, (b) model inputs changed and the last training is ≥ 30 days old, or
(c) `--force-retrain` is given. The decision and its reason are written to `audit_log`
(`action='pipeline_state'`).

A first full run takes about 45 minutes, of which roughly 35 are model training: the Bayesian model
runs 4 chains × 12 000 sweeps per target with a spatial block update, plus rolling-origin refits and
prior-sensitivity variants. The fitted Model B posterior is saved to `data/analytical/models/` and reused
by the scenario API, so simulations do not refit.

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

Without the PostGIS extension the export still runs (tables and `geometry_geojson` as text) and warns;
add `--require-postgis` to fail instead. Row counts are checked after each table.

> Not executed during development. `tests/test_postgres_export.py` runs the export against an embedded
> PostgreSQL 16 when `pgserver` is installed (`pip install pgserver "psycopg[binary]>=3.2"`); starting that
> server was not permitted in the build session, so the test was written but has not run.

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

### Arabic interface

Interface strings are written in English in the components and translated through `src/lib/ar.ts` (English text → Arabic). `src/lib/i18n.tsx` holds the language state, the `dir`/`lang` attributes and the bidirectional-text helpers. Values from the API (layer labels, statuses, market towns) go through the same table; place names come from `/api/v1/geography/localities` and `/states` (`name_ar`).

```bash
npm run check:i18n          # every literal passed to t()/tr() has an Arabic entry (exits 1 if not)
```

Strings chosen at run time are covered by `e2e/arabic.spec.ts`, which fails if any page asks for a translation that does not exist.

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

## Vercel deployment

The public site (https://thara-vert.vercel.app) runs the whole stack on Vercel: the built frontend is served as
static files and the FastAPI app runs as one Python function that opens the bundled `thara.duckdb` read-only.
Simulation and optimisation work; their runs are not written to the audit log there (`THARA_READ_ONLY=1`),
because Vercel's file system is read-only.

```bash
python scripts/vercel_bundle.py        # build the frontend, assemble .vercel-bundle/ (gitignored)
cd .vercel-bundle
vercel link --project thara            # first time only
vercel deploy --prod
```

The bundle contains only the built site, `backend/thara`, the database and the few files the API reads
(model outputs, two processed parquet files, snapshot manifests): about 116 MB. `.env`, raw downloads and the
pipeline are never copied, and the bundle's `.vercelignore` excludes any `.env*` file. The runtime
requirements (`deploy/vercel/requirements.txt`) leave out pyarrow and scikit-learn, which only the pipeline
needs, to keep the function under Vercel's 500 MB limit. To publish new data, rerun the pipeline locally, then
rebuild the bundle and deploy again. The repository-root `vercel.json` turns off Vercel's automatic deploys on
`git push`: the repository itself is not deployable, only the bundle is. Check a deployment with
`THARA_BASE_URL=https://thara-vert.vercel.app npx playwright test`.

## Tests

```bash
cd backend && python -m pytest                  # 109 tests (+1 skipped unless pgserver): units, models, data integrity, API contract, read-only mode
# integrity/API tests skip automatically when data/thara.duckdb does not exist

cd frontend
npx playwright install chromium
npx playwright test                             # needs API on :8000 and Vite on :5173
THARA_E2E_START=1 npx playwright test           # or let Playwright start Vite itself
THARA_BASE_URL=http://localhost:4173 npx playwright test -g "light theme"   # run against a demo/preview build
```

The Playwright suite opens all 14 pages in both themes. It fails on any console error, page
error or failed API call. It also checks the model disclaimers, the "No data — not zero" map
legend, the region panel, a scenario simulation, an optimisation solve and the theme toggle.
`e2e/mobile.spec.ts` (19 tests) opens every page on a phone-sized screen and checks it fits the width, that the tab bar and menu navigate, that the locality panel opens as a bottom sheet, that the terminology search filters, and that the report and menu work in Arabic.
`e2e/arabic.spec.ts` (21 tests) opens every page in Arabic and checks right-to-left layout, Arabic place names, every map layer, the famine disclaimer, scenario and optimisation results, and that no string is untranslated.
