"""Analytical database (DuckDB local mode; schema is PostgreSQL-compatible).

Geometries are stored as GeoJSON text in DuckDB for portability. The PostGIS
export (``thara.storage.postgres``) converts them to ``geometry`` columns.
"""
from __future__ import annotations

from contextlib import contextmanager

import duckdb

from thara.config import settings

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS data_sources (
    source_id VARCHAR PRIMARY KEY, provider VARCHAR, name VARCHAR, homepage VARCHAR,
    access VARCHAR, notes VARCHAR
);
CREATE TABLE IF NOT EXISTS datasets (
    dataset_id VARCHAR PRIMARY KEY, source_id VARCHAR, name VARCHAR, connector VARCHAR,
    original_url VARCHAR, license VARCHAR, spatial_resolution VARCHAR, temporal_resolution VARCHAR,
    variables VARCHAR, units VARCHAR, methodology VARCHAR, limitations VARCHAR,
    update_policy_days INTEGER, access VARCHAR, sensitive BOOLEAN, enabled BOOLEAN, tags VARCHAR,
    -- runtime status
    last_retrieved_at VARCHAR, last_snapshot VARCHAR, last_status VARCHAR, last_error VARCHAR,
    publication_date VARCHAR, observation_start DATE, observation_end DATE,
    n_observations BIGINT, geographic_coverage VARCHAR
);
CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id VARCHAR, dataset_id VARCHAR, started_at VARCHAR, finished_at VARCHAR,
    status VARCHAR, snapshot VARCHAR, changed BOOLEAN, n_files INTEGER, bytes BIGINT, message VARCHAR
);
CREATE TABLE IF NOT EXISTS geo_units (
    geo_id VARCHAR PRIMARY KEY,          -- COD p-code (SD, SD01, SD01001)
    level INTEGER,                       -- 0 country, 1 state, 2 locality
    name_en VARCHAR, name_ar VARCHAR, parent_id VARCHAR, adm1_id VARCHAR, adm1_name VARCHAR,
    centroid_lon DOUBLE, centroid_lat DOUBLE, area_km2 DOUBLE,
    population DOUBLE, population_year INTEGER, population_source VARCHAR,
    valid_on VARCHAR, boundary_version VARCHAR, geometry_geojson VARCHAR
);
CREATE TABLE IF NOT EXISTS geo_aliases (
    alias_norm VARCHAR, alias VARCHAR, geo_id VARCHAR, level INTEGER, source VARCHAR
);
CREATE TABLE IF NOT EXISTS geo_adjacency (
    geo_id VARCHAR, neighbor_id VARCHAR, level INTEGER, shared_border_km DOUBLE
);
CREATE TABLE IF NOT EXISTS observations (
    observation_id VARCHAR, source_id VARCHAR, dataset_id VARCHAR, indicator VARCHAR,
    geographic_id VARCHAR, geographic_name VARCHAR, geographic_level VARCHAR,
    geo_match_method VARCHAR,
    observation_date DATE, reporting_period_start DATE, reporting_period_end DATE,
    value DOUBLE, unit VARCHAR, original_value VARCHAR, original_unit VARCHAR,
    source_url VARCHAR, publication_date DATE, retrieval_date VARCHAR,
    quality_score DOUBLE, confidence_level VARCHAR, missingness_status VARCHAR,
    processing_version VARCHAR, data_nature VARCHAR, attributes VARCHAR
);
CREATE TABLE IF NOT EXISTS indicators (
    indicator VARCHAR PRIMARY KEY, label VARCHAR, unit VARCHAR, description VARCHAR,
    domain VARCHAR, higher_is_worse BOOLEAN, data_nature VARCHAR
);
CREATE TABLE IF NOT EXISTS data_quality_reports (
    report_id VARCHAR, dataset_id VARCHAR, check_name VARCHAR, status VARCHAR,
    detail VARCHAR, n_affected BIGINT, created_at VARCHAR
);
CREATE TABLE IF NOT EXISTS model_versions (
    model_id VARCHAR, version VARCHAR, name VARCHAR, family VARCHAR, status VARCHAR,
    research_grade VARCHAR, trained_at VARCHAR, dataset_snapshot VARCHAR, feature_version VARCHAR,
    hyperparameters VARCHAR, random_seed INTEGER, code_revision VARCHAR,
    training_period VARCHAR, n_train BIGINT, target VARCHAR, features VARCHAR,
    validation_strategy VARCHAR, horizon VARCHAR, notes VARCHAR,
    PRIMARY KEY (model_id, version)
);
CREATE TABLE IF NOT EXISTS model_evaluations (
    model_id VARCHAR, version VARCHAR, split_strategy VARCHAR, fold VARCHAR, segment VARCHAR,
    metric VARCHAR, value DOUBLE, n BIGINT, created_at VARCHAR
);
CREATE TABLE IF NOT EXISTS model_predictions (
    model_id VARCHAR, version VARCHAR, geographic_id VARCHAR, geographic_level VARCHAR,
    target VARCHAR, issue_date DATE, target_period_start DATE, target_period_end DATE,
    horizon_months INTEGER, point DOUBLE, lower DOUBLE, upper DOUBLE, interval_level DOUBLE,
    probabilities VARCHAR, contributions VARCHAR, inputs_available VARCHAR,
    data_completeness DOUBLE, observation_status VARCHAR, data_nature VARCHAR, created_at VARCHAR
);
CREATE TABLE IF NOT EXISTS scenario_definitions (
    scenario_id VARCHAR PRIMARY KEY, name VARCHAR, description VARCHAR, shocks VARCHAR,
    created_at VARCHAR, data_nature VARCHAR
);
CREATE TABLE IF NOT EXISTS audit_log (
    ts VARCHAR, actor VARCHAR, action VARCHAR, target VARCHAR, detail VARCHAR
);
"""


def connect(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    if settings.read_only:
        # read-only file system: never write, and keep DuckDB's scratch files in the writable temp directory
        import tempfile
        tmp = tempfile.gettempdir()
        return duckdb.connect(str(settings.duckdb_path), read_only=True,
                              config={"temp_directory": f"{tmp}/duckdb", "home_directory": tmp})
    settings.duckdb_path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(settings.duckdb_path), read_only=read_only)
    return con


@contextmanager
def session(read_only: bool = False):
    con = connect(read_only=read_only)
    try:
        yield con
    finally:
        con.close()


def init_schema() -> None:
    with session() as con:
        con.execute(SCHEMA_SQL)


def replace_table_rows(con, table: str, df, where: str | None = None, params: list | None = None) -> None:
    """Delete rows matching ``where`` then insert ``df`` (by column name)."""
    if where:
        con.execute(f"DELETE FROM {table} WHERE {where}", params or [])
    else:
        con.execute(f"DELETE FROM {table}")
    if df is None or len(df) == 0:
        return
    con.register("_df_in", df)
    cols = ", ".join(f'"{c}"' for c in df.columns)
    con.execute(f"INSERT INTO {table} ({cols}) SELECT {cols} FROM _df_in")
    con.unregister("_df_in")
