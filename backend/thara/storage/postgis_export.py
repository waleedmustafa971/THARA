"""Mirror the analytical DuckDB store into PostgreSQL/PostGIS.

    THARA_POSTGRES_DSN=postgresql://user:pw@host:5432/thara python -m thara.storage.postgis_export

DuckDB is the primary store (single-file, reproducible). This exporter creates schema
`thara` in PostGIS with the same tables; geo_units gets a real geometry column
(MultiPolygon, EPSG:4326) built from the stored GeoJSON so GIS tools can use it.
Tables are replaced on every run (idempotent) and row counts are verified after COPY.
Requires `psycopg[binary]>=3.2`.

Without the PostGIS extension (``require_postgis=False``, the default) the tables are still
exported and `geometry_geojson` stays available as text; only the `geom` column and its GiST
index are skipped, with a warning. Pass ``--require-postgis`` to fail instead.

Status: NOT executed in the development environment. tests/test_postgres_export.py exercises it
against an embedded PostgreSQL 16 (no PostGIS) when `pgserver` is installed; starting that server
was not permitted in the build session, so the test was written but has not run. The PostGIS
geometry step has never been executed.
"""
from __future__ import annotations

import io
import logging
import sys

import pandas as pd

from thara.config import settings
from thara.storage import db

log = logging.getLogger(__name__)

TABLES = ["data_sources", "datasets", "ingestion_runs", "geo_units", "geo_aliases", "geo_adjacency", "observations",
          "indicators", "data_quality_reports", "model_versions", "model_evaluations", "model_predictions",
          "scenario_definitions", "audit_log", "features_adm2_monthly", "ipc_targets", "model_panel", "forecast_frame"]

PG_TYPES = {"VARCHAR": "text", "DOUBLE": "double precision", "FLOAT": "real", "BIGINT": "bigint", "INTEGER": "integer",
            "BOOLEAN": "boolean", "DATE": "date", "TIMESTAMP": "timestamp", "TIMESTAMP WITH TIME ZONE": "timestamptz",
            "JSON": "jsonb", "HUGEINT": "numeric", "SMALLINT": "smallint", "TINYINT": "smallint", "UBIGINT": "numeric"}


def _pg_type(duck_type: str) -> str:
    t = duck_type.upper()
    if t.startswith("DECIMAL"):
        return "numeric"
    if t.startswith("TIMESTAMP"):
        return "timestamptz" if "TIME ZONE" in t else "timestamp"
    return PG_TYPES.get(t, "text")


def export(dsn: str | None = None, tables: list[str] | None = None, require_postgis: bool = False,
           schema: str = "thara") -> dict:
    try:
        import psycopg
    except ImportError as e:  # pragma: no cover
        raise SystemExit("psycopg is required: pip install 'psycopg[binary]>=3.2'") from e
    dsn = dsn or settings.postgres_dsn
    if not dsn:
        raise SystemExit("Set THARA_POSTGRES_DSN")
    out: dict = {"tables": {}, "postgis": False}
    with db.session(read_only=True) as duck, psycopg.connect(dsn, autocommit=False) as pg:
        with pg.cursor() as cur:
            try:
                cur.execute("CREATE EXTENSION IF NOT EXISTS postgis")
                pg.commit()
                out["postgis"] = True
            except psycopg.Error as e:
                pg.rollback()
                if require_postgis:
                    raise SystemExit(f"PostGIS extension unavailable: {type(e).__name__}") from e
                log.warning("PostGIS unavailable: exporting without the geom column (geometry_geojson kept as text)")
            cur.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
        existing = {r[0] for r in duck.execute("SELECT table_name FROM information_schema.tables").fetchall()}
        for t in tables or TABLES:
            if t not in existing:
                continue
            cols = duck.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name=? "
                                "ORDER BY ordinal_position", [t]).fetchall()
            ddl = ", ".join(f'"{c}" {_pg_type(ty)}' for c, ty in cols)
            df: pd.DataFrame = duck.execute(f"SELECT * FROM {t}").df()
            with pg.cursor() as cur:
                cur.execute(f'DROP TABLE IF EXISTS "{schema}"."{t}" CASCADE; CREATE TABLE "{schema}"."{t}" ({ddl});')
                buf = io.StringIO()
                df.to_csv(buf, index=False, header=False, na_rep="\\N")
                buf.seek(0)
                collist = ", ".join(f'"{c}"' for c, _ in cols)
                with cur.copy(f'COPY "{schema}"."{t}" ({collist}) FROM STDIN WITH (FORMAT csv, NULL \'\\N\')') as cp:
                    while chunk := buf.read(1 << 20):
                        cp.write(chunk)
                if t == "geo_units":
                    cur.execute(f'ALTER TABLE "{schema}".geo_units ADD PRIMARY KEY (geo_id)')
                    if out["postgis"]:
                        cur.execute(f"""ALTER TABLE "{schema}".geo_units ADD COLUMN geom geometry(MultiPolygon, 4326);
                                       UPDATE "{schema}".geo_units
                                          SET geom = ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(geometry_geojson), 4326))
                                        WHERE geometry_geojson IS NOT NULL;
                                       CREATE INDEX ON "{schema}".geo_units USING gist (geom);""")
                if t == "observations":
                    cur.execute(f"""CREATE INDEX ON "{schema}".observations (dataset_id, indicator);
                                    CREATE INDEX ON "{schema}".observations (geographic_id, observation_date);""")
                cur.execute(f'SELECT count(*) FROM "{schema}"."{t}"')
                n_pg = cur.fetchone()[0]
            if n_pg != len(df):
                pg.rollback()
                raise RuntimeError(f"row count mismatch for {t}: duckdb {len(df)} vs postgres {n_pg}")
            pg.commit()
            out["tables"][t] = len(df)
            log.info("exported %s (%d rows)", t, len(df))
    return out


if __name__ == "__main__":  # pragma: no cover
    logging.basicConfig(level=logging.INFO)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    print(export(args[0] if args else None, require_postgis="--require-postgis" in sys.argv))
