"""API contract tests."""
import pytest

from .conftest import needs_db

pytestmark = needs_db

GET_ENDPOINTS = [
    "/api/v1/health", "/api/v1/overview", "/api/v1/geography/states", "/api/v1/geography/localities",
    "/api/v1/geography/geojson?level=1", "/api/v1/observations?limit=3", "/api/v1/indicators",
    "/api/v1/food-security/observations?level=adm1&limit=3", "/api/v1/food-security/analyses",
    "/api/v1/food-security/forecasts", "/api/v1/famine-risk/estimates", "/api/v1/agriculture/stress",
    "/api/v1/markets/prices", "/api/v1/displacement", "/api/v1/map/layers", "/api/v1/models",
    "/api/v1/models/comparison/food-security", "/api/v1/models/comparison/prices", "/api/v1/features",
    "/api/v1/data-sources", "/api/v1/data-quality", "/api/v1/audit-log", "/api/v1/scenarios",
]


@pytest.mark.parametrize("path", GET_ENDPOINTS)
def test_get_endpoints_ok(api, path):
    r = api.get(path)
    assert r.status_code == 200, r.text[:300]


def test_pagination_and_filters(api):
    a = api.get("/api/v1/observations?indicator=ipc_phase3plus_share&limit=5&offset=0").json()
    b = api.get("/api/v1/observations?indicator=ipc_phase3plus_share&limit=5&offset=5").json()
    assert a["total"] == b["total"] > 10
    assert len(a["items"]) == 5
    assert {x["observation_id"] for x in a["items"]}.isdisjoint({x["observation_id"] for x in b["items"]})
    assert all(x["indicator"] == "ipc_phase3plus_share" for x in a["items"])


def test_limit_is_capped(api):
    assert api.get("/api/v1/observations?limit=100000").status_code == 422


@pytest.mark.parametrize("layer", ["ipc_official", "model_risk", "rainfall", "coverage"])
def test_map_layers_carry_data_nature(api, layer):
    j = api.get(f"/api/v1/map/layer/{layer}").json()
    assert j["data_nature"]
    assert j["values"]


def test_model_layer_has_disclaimer(api):
    j = api.get("/api/v1/map/layer/model_risk").json()
    assert j["data_nature"] == "model_estimate"
    assert "not IPC classifications" in j["disclaimer"]


def test_famine_endpoint_never_declares_famine(api):
    j = api.get("/api/v1/famine-risk/estimates").json()
    assert "cannot establish famine" in j["interpretation"]
    for e in j["estimates"][:20]:
        assert e["data_nature"] == "model_estimate"
        assert "phase" not in (e.get("target") or "") or e["target"].endswith("share")


def test_unknown_layer_404(api):
    assert api.get("/api/v1/map/layer/nope").status_code == 404


def test_region_profile(api):
    j = api.get("/api/v1/regions/SD02114").json()
    assert j["unit"]["geo_id"] == "SD02114"
    assert "disclaimer" in j


def test_optimisation_endpoint(api):
    r = api.post("/api/v1/optimization/run", json={"budget_usd": 1_000_000})
    assert r.status_code == 200
    j = r.json()
    assert j["data_nature"] == "hypothetical_scenario" and j["budget_used_usd"] <= 1_000_000 + 1


def test_optimisation_validation(api):
    assert api.post("/api/v1/optimization/run", json={"budget_usd": -5}).status_code == 422


def test_every_model_evaluation_endpoint(api):
    for m in api.get("/api/v1/models").json():
        r = api.get(f"/api/v1/models/{m['model_id']}/evaluation")
        assert r.status_code == 200, m["model_id"]
