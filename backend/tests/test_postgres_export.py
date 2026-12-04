"""PostgreSQL mirror against a throwaway embedded server (skipped unless `pgserver` and `psycopg` are importable).

    pip install pgserver "psycopg[binary]>=3.2"   # dev-only; PostgreSQL 16 without PostGIS

Written but not yet executed: starting the embedded server was not permitted in the build session.
"""
import pytest

from .conftest import needs_db

pgserver = pytest.importorskip("pgserver")
psycopg = pytest.importorskip("psycopg")
pytestmark = needs_db

TABLES = ["data_sources", "datasets", "geo_units", "geo_adjacency", "model_versions", "model_evaluations", "audit_log"]


@pytest.fixture(scope="module")
def pg_uri(tmp_path_factory):
    srv = pgserver.get_server(tmp_path_factory.mktemp("pgdata"), cleanup_mode="stop")
    yield srv.get_uri()
    srv.cleanup()


def test_export_mirrors_tables_and_counts(pg_uri):
    from thara.storage import db
    from thara.storage.postgis_export import export
    out = export(pg_uri, tables=TABLES, schema="thara_test")
    assert out["postgis"] is False                    # no PostGIS here: the export degrades, it does not fail
    with db.session(read_only=True) as duck, psycopg.connect(pg_uri) as pg:
        for t in TABLES:
            n = duck.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
            assert out["tables"][t] == n
            assert pg.execute(f'SELECT count(*) FROM thara_test."{t}"').fetchone()[0] == n
        # values survive the CSV round trip (numbers, text with commas/quotes, NULL)
        d = duck.execute("SELECT geo_id, population, name_en FROM geo_units ORDER BY geo_id LIMIT 50").fetchall()
        p = pg.execute("SELECT geo_id, population, name_en FROM thara_test.geo_units ORDER BY geo_id LIMIT 50").fetchall()
        assert d == p
        assert pg.execute("SELECT count(*) FROM thara_test.geo_units WHERE geometry_geojson IS NOT NULL").fetchone()[0] > 0
        assert pg.execute("SELECT count(*) FROM information_schema.table_constraints WHERE table_schema='thara_test' "
                          "AND table_name='geo_units' AND constraint_type='PRIMARY KEY'").fetchone()[0] == 1


def test_export_is_idempotent(pg_uri):
    from thara.storage.postgis_export import export
    a = export(pg_uri, tables=["datasets"], schema="thara_test")
    b = export(pg_uri, tables=["datasets"], schema="thara_test")
    assert a["tables"] == b["tables"]


def test_require_postgis_fails_loudly(pg_uri):
    from thara.storage.postgis_export import export
    with pytest.raises(SystemExit, match="PostGIS"):
        export(pg_uri, tables=["datasets"], require_postgis=True, schema="thara_test")
