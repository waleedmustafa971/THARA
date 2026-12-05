# THARA — Sudan Food Security Intelligence & Predictive Humanitarian Modelling

THARA integrates public humanitarian, food-security, market, climate, conflict and
displacement data for Sudan. It shows every value with its provenance and observation
status, and runs a set of **validated, explicitly uncertain** models (A–H) on top.

> **What THARA is not.** It does not produce IPC classifications and never declares
> famine. Model outputs are labelled `model_estimate` / `model_forecast` and always
> carry a disclaimer. Only the IPC (Famine Review Committee) can classify famine.
> See [docs/ETHICS.md](docs/ETHICS.md).

**Live site:** https://thara-vert.vercel.app (English and Arabic; works on phones and can be added to the home
screen). Start with the **Situation Report** for a plain-language summary, and the **Terminology** page for
what the terms mean.

| | |
|---|---|
| Backend | Python 3.12, DuckDB (primary store), FastAPI `/api/v1`, optional PostGIS mirror |
| Models | statsmodels, scikit-learn, LightGBM, exact Gibbs sampler (NumPy), HiGHS LP (SciPy) |
| Frontend | React 19 + TypeScript + Vite, MapLibre GL (offline, no basemap tiles), ECharts; light & dark; English & Arabic (right-to-left) |
| Tests | pytest (109 + 1 optional PostgreSQL test) · Playwright (78: 14 pages × 2 themes, 14 pages in Arabic, 19 phone-layout tests, interactions) |

## Quick start

```bash
# backend
python -m venv .venv && .venv/Scripts/activate        # (Linux/macOS: source .venv/bin/activate)
pip install -r backend/requirements.txt
cd backend
python -m thara.pipeline.run all          # ingest → check → normalise → features → models → quality (~15 min)
uvicorn thara.api.main:app --port 8000    # API + OpenAPI docs at http://127.0.0.1:8000/docs

# frontend (second terminal)
cd frontend && npm ci && npm run dev      # http://localhost:5173 (proxies /api → :8000)
```

No credentials are needed: every enabled dataset is openly licensed. Optional
connectors (IPC API, ACLED, NASA Earthdata) stay disabled until their environment
variables are set; see [.env.example](.env.example).

**Static demo** (no backend): `python -m thara.demo` freezes real API responses into
`frontend/public/demo/`, then `VITE_DEMO=1 npm run build`. The UI shows a
"Demo snapshot · static data as of …" badge and disables simulation and optimisation.

**Situation report and terminology.** `/report` is written for decision makers and the public: key messages,
how many people are going hungry and where, what is expected, what is driving it, children's nutrition, how
confident the figures are, and how to use them. Every number comes from the live data (`/api/v1/report`), and
official IPC figures are labelled apart from THARA model estimates. It prints cleanly or saves as PDF.
`/glossary` explains 50 terms in everyday English and Arabic, searchable and grouped by topic.

**Phone layout.** Below 760 px the interface becomes an app: a top bar, a bottom tab bar (Home, Map, Report,
Risk, More), a full-screen menu with every page and the settings, and the locality panel as a bottom sheet.
A web app manifest and icons let it be installed to a phone's home screen.

**Arabic interface.** The language button in the header switches the whole interface to Arabic, laid out right to left; the choice is remembered. Place names come from the Arabic names in the OCHA COD-AB gazetteer. Numbers keep Western digits, and charts and the map keep time running left to right. Dataset descriptions, quality-check details and feature definitions from the registries stay in English, and a note says so. The Arabic wording was written for this project and should be reviewed by a Sudanese Arabic speaker familiar with IPC terminology before wider use.

## Documentation

| Document | Contents |
|---|---|
| [docs/INSTALL.md](docs/INSTALL.md) | Installation, configuration, pipeline commands, scheduling, Docker, Vercel deployment, testing |
| [docs/DATA.md](docs/DATA.md) | Sources, data layers, schema, geography, missing-data policy, credentials |
| [docs/API.md](docs/API.md) | REST endpoints, filters, pagination, response labelling |
| [docs/models/](docs/models/README.md) | One page per model (A–H): method, validation, actual results, limitations |
| [docs/ETHICS.md](docs/ETHICS.md) | Interpretation rules, sensitive data, licensing |
| [docs/AUDIT_REPORT.md](docs/AUDIT_REPORT.md) | **Final audit**: what is implemented, what data was retrieved, metrics, limitations |
| [docs/generated/](docs/generated) | Inventory, metrics and coverage tables regenerated from the DB (`python -m thara.reports`) |

## Repository layout

```
backend/thara/
  config.py            settings (env vars only for credentials)
  registry/sources.py  source & dataset catalogue (licence, access, update policy)
  ingest/              polite HTTP client + connectors (HDX/HAPI, WFP, IOM, FAO, WB, FEWS NET, JRC ASAP, optional IPC/ACLED/IMERG)
  storage/             raw snapshots (immutable, SHA-256 manifests), DuckDB schema, PostGIS export
  normalize/           raw → unified observation schema with provenance & missingness
  features/            locality-month features, IPC targets, model panel
  models/              A food security · B Bayesian risk · C spatial · D environment · E prices
                       F displacement · G optimisation · H scenarios · evaluation · registry
  quality/             validation checks, freshness, per-locality observation status
  pipeline/run.py      CLI orchestration, retraining decisions, scheduler
  api/main.py          FastAPI app
  demo.py, reports.py  static demo snapshot, generated reports
frontend/src/          pages/ (14), components/ (map, charts, tables, phone navigation), lib/ (API, theme, i18n, glossary)
deploy/vercel/         Vercel entry point, runtime requirements, config  (bundled by scripts/vercel_bundle.py)
data/                  raw/ processed/ analytical/ thara.duckdb   (not committed; rebuilt by the pipeline)
```
