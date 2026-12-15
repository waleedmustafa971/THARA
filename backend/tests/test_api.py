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
    "/api/v1/data-sources", "/api/v1/data-quality", "/api/v1/audit-log", "/api/v1/scenarios", "/api/v1/report",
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


@pytest.mark.parametrize("layer", ["ipc_official", "model_risk", "rainfall", "coverage", "lisa_change", "lisa_level",
                                   "crop_vegetation", "wasting_2018", "verified_incidents", "access_watch",
                                   "hospital_access", "partners_change", "population_ratio"])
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


def test_api_key_enforced_when_configured(api, monkeypatch):
    monkeypatch.setenv("THARA_API_KEY", "test-key-123")
    assert api.get("/api/v1/health").status_code == 200            # health stays open
    r = api.get("/api/v1/overview")
    assert r.status_code == 401 and "test-key-123" not in r.text
    assert api.get("/api/v1/overview", headers={"X-API-Key": "wrong"}).status_code == 401
    assert api.get("/api/v1/overview", headers={"X-API-Key": "test-key-123"}).status_code == 200
    assert api.get("/api/v1/overview", headers={"Authorization": "Bearer test-key-123"}).status_code == 200
    monkeypatch.delenv("THARA_API_KEY")
    assert api.get("/api/v1/overview").status_code == 200           # open by default


def test_post_rate_limit(api, monkeypatch):
    monkeypatch.setenv("THARA_POST_RATE_LIMIT", "1")
    codes = [api.post("/api/v1/optimization/run", json={"budget_usd": -1}).status_code for _ in range(3)]
    # at most one request per minute gets through (422: invalid body, rejected after the limiter)
    assert codes[-1] == 429 and codes[1] == 429 and set(codes) <= {422, 429}
    assert "Retry-After" in api.post("/api/v1/optimization/run", json={}).headers
    assert api.get("/api/v1/health").status_code == 200             # GETs are not rate-limited


def test_lisa_layer_reports_multiple_testing(api):
    j = api.get("/api/v1/map/layer/lisa_change").json()
    assert j["n_significant_fdr"] <= j["n_significant_p05"] <= j["n_tests"]
    assert "expected by chance" in j["note"] and "not a classification" in j["note"]
    allowed = {"High-High", "Low-Low", "High-Low", "Low-High", "not significant", "no data", "no neighbours"}
    assert {v["value"] for v in j["values"]} <= allowed


def test_lisa_layer_keeps_input_value_and_cluster(api):
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("error")                      # duplicate columns would warn and drop data
        j = api.get("/api/v1/map/layer/lisa_level").json()
    v = [x for x in j["values"] if x["p_value"] is not None][0]
    assert isinstance(v["value"], str) and isinstance(v["input_value"], float)


def test_wasting_layer_is_labelled_pre_war_with_intervals(api):
    j = api.get("/api/v1/map/layer/wasting_2018").json()
    assert j["period"] == "2018" and "before the April 2023 war" in j["note"]
    assert all(v["ci95_low"] <= v["value"] <= v["ci95_high"] for v in j["values"])


def test_verified_incidents_layer_counts_documented_incidents_without_zeros(api):
    j = api.get("/api/v1/map/layer/verified_incidents").json()
    assert "ACLED rows excluded" in j["source"] and "not no violence" in j["note"]
    assert all(v["value"] >= 1 for v in j["values"])  # localities without a documented incident carry no value


def test_region_lists_documented_incidents_with_source_split(api):
    geo = api.get("/api/v1/map/layer/verified_incidents").json()["values"][0]["geo_id"]
    j = api.get(f"/api/v1/regions/{geo}").json()
    assert j["verified_incidents"] and all(sum(r["by_source"].values()) == r["incidents"] for r in j["verified_incidents"])
    assert any(s["dataset_id"] == "sudan_shahid_verified" for s in j["sources"])


def test_health_access_endpoint_states_it_is_not_a_forecast(api):
    j = api.get("/api/v1/health-access").json()
    assert len(j["signals"]) == 5 and "not a forecast" in j["note"]
    assert len(j["localities"]) == 189 and j["presence"] and j["national_incidents"] and j["funding"]
    assert all(0 <= r["n_flags"] <= r["n_signals_observed"] <= 5 for r in j["localities"])


def test_region_has_access_section(api):
    j = api.get("/api/v1/regions/SD02114").json()
    a = j["access"]
    assert a["watch"] and a["series"] and "hospital_60" in a and "population_worldpop" in a


def test_agriculture_endpoint_has_state_production_and_mask_comparison(api):
    j = api.get("/api/v1/agriculture/stress").json()
    assert j["state_production"] and {"geo_id", "ag_year", "log_anomaly"} <= set(j["state_production"][0])
    assert j["mask_comparison"] and all(r["verdict"] for r in j["mask_comparison"])


def test_region_includes_nutrition(api):
    j = api.get("/api/v1/regions/SD02136").json()   # Um Kadada (North Darfur), surveyed in S3M II
    sets = {n["dataset_id"] for n in j["nutrition"]}
    assert sets == {"unicef_gam_caseload_sdn", "s3m_ii_sdn_2018"}


def test_report_facts_are_consistent_with_their_sources(api):
    j = api.get("/api/v1/report").json()
    ipc = j["ipc"]
    assert 0 < ipc["phase3plus_share"] <= 1 and ipc["phase3plus_population"] <= ipc["population_analyzed"]
    shares = [s["share"] for s in j["states"]]
    assert shares == sorted(shares, reverse=True) and all(0 <= x <= 1 for x in shares)
    # state shares are population-weighted over parts, never an average of published part shares
    for s in j["states"]:
        assert abs(s["share"] - s["phase3plus_population"] / s["population_analyzed"]) < 1e-9
    m = j["model"]
    assert 0 <= m["n_high"] <= m["n"] and len(m["top"]) <= 5
    assert all(t["lower"] <= t["point"] <= t["upper"] for t in m["top"])
    assert j["harvest"]["n_below"] <= j["harvest"]["n_states"]
    assert j["nutrition"]["s3m_year"] == 2018


def test_read_only_mode_serves_runs_without_writing(monkeypatch):
    """Deployments with a read-only file system (THARA_READ_ONLY=1): scenario and optimisation runs still work
    and nothing is written to the database."""
    import dataclasses

    import thara.config
    import thara.storage.db as db
    from thara.api.main import OptimizationRequest, optimize
    from thara.models.scenarios import simulate

    def audit_rows():
        with db.session(read_only=True) as con:
            return con.execute("SELECT count(*) FROM audit_log").fetchone()[0], \
                con.execute("SELECT count(*) FROM scenario_definitions").fetchone()[0]

    before = audit_rows()
    ro = dataclasses.replace(thara.config.settings, read_only=True)
    monkeypatch.setattr(thara.config, "settings", ro)
    monkeypatch.setattr(db, "settings", ro)
    with db.session() as con:  # read-only even when a writable session is asked for
        with pytest.raises(Exception):
            con.execute("CREATE TABLE _ro_probe (x INT)")
    assert simulate({"name": "ro", "price_change_pct": 20})["scenario_id"]
    assert optimize(OptimizationRequest())["status"] == "optimal"
    monkeypatch.undo()
    assert audit_rows() == before
