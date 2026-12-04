import pytest

from thara.config import settings

HAS_DB = settings.duckdb_path.exists()
needs_db = pytest.mark.skipif(not HAS_DB, reason="analytical database not built (run `python -m thara.pipeline.run all`)")


@pytest.fixture(scope="session")
def api():
    from fastapi.testclient import TestClient

    from thara.api.main import app
    return TestClient(app)
