"""Mirror the analytical DuckDB store into PostgreSQL/PostGIS.

    THARA_POSTGRES_DSN=postgresql://user:pw@host:5432/thara python -m thara.storage.postgis_export

DuckDB is the primary store (single-file, reproducible). This exporter creates schema
`thara` in PostGIS with the same tables; geo_units gets a real geometry column
(MultiPolygon, EPSG:4326) built from the stored GeoJSON so GIS tools can use it.
Tables are replaced on every run (idempotent). Requires `psycopg[binary]>=3.2`.

Status: written against PostgreSQL 17 / PostGIS 3.5 but not executed in the
development environment (no PostgreSQL available) — see docs/AUDIT_REPORT.md.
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


def export(dsn: str | None = None, tables: list[str] | None = None) -> dict:
    try:
        import psycopg
    except ImportError as e:  # pragma: no cover
        raise SystemExit("psycopg is required: pip install 'psycopg[binary]>=3.2'") from e
    dsn = dsn or settings.postgres_dsn
    if not dsn:
        raise SystemExit("Set THARA_POSTGRES_DSN")
    out = {}
    with db.session(read_only=True) as duck, psycopg.connect(dsn, autocommit=False) as pg:
        with pg.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS postgis; CREATE SCHEMA IF NOT EXISTS thara;")
        existing = {r[0] for r in duck.execute("SELECT table_name FROM information_schema.tables").fetchall()}
        for t in tables or TABLES:
            if t not in existing:
                continue
            cols = duck.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name=? "
                                "ORDER BY ordinal_position", [t]).fetchall()
            ddl = ", ".join(f'"{c}" {_pg_type(ty)}' for c, ty in cols)
            df: pd.DataFrame = duck.execute(f"SELECT * FROM {t}").df()
            with pg.cursor() as cur:
                cur.execute(f'DROP TABLE IF EXISTS thara."{t}" CASCADE; CREATE TABLE thara."{t}" ({ddl});')
                buf = io.StringIO()
                df.to_csv(buf, index=False, header=False, na_rep="\\N")
                buf.seek(0)
                collist = ", ".join(f'"{c}"' for c, _ in cols)
                with cur.copy(f'COPY thara."{t}" ({collist}) FROM STDIN WITH (FORMAT csv, NULL \'\\N\')') as cp:
                    while chunk := buf.read(1 << 20):
                        cp.write(chunk)
                if t == "geo_units":
                    cur.execute("""ALTER TABLE thara.geo_units ADD COLUMN geom geometry(MultiPolygon, 4326);
                                   UPDATE thara.geo_units SET geom = ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(geometry_geojson), 4326))
                                     WHERE geometry_geojson IS NOT NULL;
                                   CREATE INDEX ON thara.geo_units USING gist (geom);
                                   ALTER TABLE thara.geo_units ADD PRIMARY KEY (geo_id);""")
                if t == "observations":
                    cur.execute("""CREATE INDEX ON thara.observations (dataset_id, indicator);
                                   CREATE INDEX ON thara.observations (geographic_id, observation_date);""")
            pg.commit()
            out[t] = len(df)
            log.info("exported %s (%d rows)", t, len(df))
    return out


if __name__ == "__main__":  # pragma: no cover
    logging.basicConfig(level=logging.INFO)
    print(export(sys.argv[1] if len(sys.argv) > 1 else None))
