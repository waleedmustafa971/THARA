"""Unit tests: pure functions with no database."""
import numpy as np
import pandas as pd
import pytest

from thara.geo.names import best_match, normalize
from thara.models import evaluation as ev
from thara.normalize.datasets import derived_area_phase


# ------------------------------------------------------------------ geography names
@pytest.mark.parametrize("a,b", [
    ("Al Fasher", "El Fasher"), ("Kutum", "KUTUM"), ("Al Geneina", "El Geneina"),
])
def test_normalize_folds_transliteration_variants(a, b):
    assert normalize(a) == normalize(b)


def test_normalize_handles_missing():
    assert normalize(None) == ""


def test_best_match_respects_cutoff():
    cands = {normalize("Kutum"): "SD02128", normalize("Kabkabiya"): "SD02127"}
    assert best_match(normalize("Kutoum"), cands)[0] == "SD02128"
    # taa-marbuta transliteration variants are left to the fuzzy step, not folded by normalize()
    assert best_match(normalize("Um Kadadah"), {normalize("Um Kadada"): "SD02125"})[0] == "SD02125"
    assert best_match(normalize("Port Sudan"), cands)[0] is None


# ------------------------------------------------------------------ IPC 20% rule
def test_derived_phase_20pct_rule():
    assert derived_area_phase({1: .5, 2: .3, 3: .15, 4: .05, 5: 0}) == 3      # 20% in 3+
    assert derived_area_phase({1: .4, 2: .3, 3: .1, 4: .2, 5: 0}) == 4        # 20% in 4+
    assert derived_area_phase({1: .75, 2: .2, 3: .05, 4: 0, 5: 0}) == 2       # 25% in 2+, 5% in 3+
    assert derived_area_phase({1: .9, 2: .05, 3: .05, 4: 0, 5: 0}) == 1       # only 10% in 2+
    assert derived_area_phase({1: .5, 2: .2, 3: .1, 4: 0, 5: .2}) == 5        # 20% in Phase 5


def test_derived_phase_missing_shares_is_none_not_phase1():
    assert derived_area_phase({1: .5, 2: .3, 3: None, 4: .05, 5: 0}) is None
    assert derived_area_phase({}) is None


# ------------------------------------------------------------------ validation splitters
def test_rolling_origin_never_trains_on_future():
    rounds = pd.Series(["2021-04"] * 3 + ["2022-04"] * 3 + ["2023-06"] * 3 + ["2024-04"] * 3)
    folds = list(ev.rolling_origin_splits(rounds, min_train_rounds=2))
    assert [f[0] for f in folds] == ["origin:2023-06", "origin:2024-04"]
    for _, tr, te in folds:
        assert rounds[tr].max() < rounds[te].min()
        assert not (tr & te).any()


def test_leave_group_out_is_disjoint_and_complete():
    g = pd.Series(list("aabbcc"))
    folds = list(ev.leave_group_out_splits(g))
    assert len(folds) == 3
    covered = np.zeros(len(g), bool)
    for _, tr, te in folds:
        assert not (tr & te).any()
        covered |= te
    assert covered.all()


# ------------------------------------------------------------------ metrics
def test_regression_metrics_and_interval_coverage():
    y = np.array([0.1, 0.2, 0.3, 0.4])
    m = ev.regression_metrics(y, y + 0.1, lower=y - 0.05, upper=y + 0.05)
    assert m["mae"] == pytest.approx(0.1)
    assert m["bias"] == pytest.approx(0.1)
    assert m["interval_coverage"] == pytest.approx(1.0)


def test_classification_false_negative_rate():
    y = np.array([1, 1, 1, 1, 0, 0])
    p = np.array([0.9, 0.8, 0.2, 0.1, 0.1, 0.6])
    m = ev.classification_metrics(y, p)
    assert m["false_negative_rate"] == pytest.approx(0.5)
    assert m["recall"] == pytest.approx(0.5)
    assert 0 <= m["brier"] <= 1


def test_ordinal_rps_perfect_forecast_is_zero():
    y = np.array([1, 3, 5])
    probs = np.eye(5)[[0, 2, 4]]
    m = ev.ordinal_metrics(y, probs)
    assert m["rps"] == pytest.approx(0.0)


def test_morans_i_detects_clustering():
    # two clusters on a line graph: strong positive autocorrelation
    n = 20
    W = np.zeros((n, n))
    for i in range(n - 1):
        W[i, i + 1] = W[i + 1, i] = 1
    vals = np.r_[np.zeros(10), np.ones(10)] + np.random.default_rng(0).normal(0, 0.05, n)
    r = ev.morans_i(vals, W, permutations=199, seed=1)
    assert r["I"] > 0.5 and r["p_value"] < 0.05


def test_morans_i_alternating_pattern_is_negative():
    n = 20
    W = np.zeros((n, n))
    for i in range(n - 1):
        W[i, i + 1] = W[i + 1, i] = 1
    r = ev.morans_i(np.tile([0.0, 1.0], n // 2), W, permutations=199, seed=1)
    assert r["I"] < -0.5


def test_credentials_redacted_from_urls():
    from thara.ingest.http import redact_url
    u = redact_url("https://api.example.org/read?country=Sudan&key=SECRET123&email=a%40b.org&page=2")
    assert "SECRET123" not in u and "a%40b.org" not in u and "a@b.org" not in u
    assert "country=Sudan" in u and "page=2" in u
    assert redact_url("https://x.org/file.csv") == "https://x.org/file.csv"
    s3 = redact_url("https://b.s3.amazonaws.com/f.csv?AWSAccessKeyId=ASIAEXAMPLE&Signature=abc&x-amz-security-token=tok&Expires=1")
    assert "ASIAEXAMPLE" not in s3 and "=abc" not in s3 and "=tok" not in s3 and "Expires=1" in s3


def test_acled_aggregation_drops_event_rows():
    from thara.ingest.connectors.others import aggregate_acled
    rows = [{"event_date": "2025-03-04", "event_type": "Battles", "sub_event_type": "Armed clash",
             "admin1": "North Darfur", "admin2": "Al Fasher", "fatalities": "3"},
            {"event_date": "2025-03-20", "event_type": "Battles", "sub_event_type": "Armed clash",
             "admin1": "North Darfur", "admin2": "Al Fasher", "fatalities": 2}]
    agg = aggregate_acled(rows)
    assert agg == [{"month": "2025-03", "admin1": "North Darfur", "admin2": "Al Fasher", "event_type": "Battles",
                    "sub_event_type": "Armed clash", "events": 2, "fatalities": 5}]
    assert "event_date" not in agg[0]


def test_shahid_aggregation_drops_acled_and_event_detail():
    from thara.ingest.connectors.others import aggregate_shahid

    def feat(src, date, lon, lat, province="North Darfur"):
        return {"geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {"source": src, "verifiedDate": date, "province": province, "isPublished": "True",
                               "url": "https://x.com/p/1", "description": "graphic detail", "actor": "['RSF']"}}

    feats = [feat("CIR Verified", "2025-03-04T00:00:00", 25.3, 13.6), feat("CIR Verified", "2025-03-20T00:00:00", 25.3, 13.6),
             feat("Satellite", "2025-03-21T00:00:00", 25.3, 13.6), feat("ACLED", "2025-03-05T00:00:00", 25.3, 13.6),
             feat("Partner Data", "2025-04-01T00:00:00", 40.0, 30.0, "Kassala (ولاية كسلا)")]
    rows, stats = aggregate_shahid(feats, lambda lons, lats: ["SD06001" if lon < 30 else None for lon in lons])
    assert sorted((r["month"], r["adm2_pcode"], r["province"], r["source"], r["incidents"]) for r in rows) == [
        ("2025-03", "SD06001", None, "CIR Verified", 2), ("2025-03", "SD06001", None, "Satellite", 1),
        ("2025-04", None, "Kassala (ولاية كسلا)", "Partner Data", 1)]
    assert stats["acled_rows_excluded"] == 1 and stats["incidents_outside_localities"] == 1
    assert all(set(r) == {"month", "adm2_pcode", "province", "source", "incidents"} for r in rows)


def test_insecurity_insight_state_names_map_to_cod_spelling():
    from thara.normalize.health_access import _state_name
    assert _state_name("Al Khartum State") == "Khartoum"
    assert _state_name("North Kordufan") == "North Kordofan"
    assert _state_name("Sennar State") == "Sennar"
    assert _state_name("No Information") is None and _state_name(None) is None


def test_three_w_connector_takes_newest_monthly_workbook_per_year():
    from thara.ingest.connectors.hdx import OchaThreeWConnector
    from thara.registry.sources import DATASET_INDEX
    c = OchaThreeWConnector(DATASET_INDEX["ocha_3w_sdn"])
    c._pkg = {"resources": [
        {"name": "2025-consolidated-3w-data-january-to-november.xlsx", "format": "XLSX",
         "last_modified": "2026-02-09T08:12:19", "size": 514243},
        {"name": "2025-consolidated-3w-data-january-to-december.xlsx", "format": "XLSX",
         "last_modified": "2026-02-09T08:04:46", "size": 559719},
        {"name": "2026-consolidated-3w-data-october.csv", "format": "CSV", "last_modified": "2026-11-26", "size": 9},
        {"name": "2026-consolidated-3w-data-january-to-july.xlsx", "format": "XLSX",
         "last_modified": "2026-08-31", "size": 339441}]}
    assert [r["name"] for r in c._matched_resources()] == [
        "2025-consolidated-3w-data-january-to-december.xlsx", "2026-consolidated-3w-data-january-to-july.xlsx"]


def test_worldpop_zonal_sums_add_up(tmp_path):
    import geopandas as gpd
    import rasterio
    from rasterio.transform import from_origin
    from shapely.geometry import box
    from thara.normalize.health_access import zonal_sums
    arr = np.arange(16, dtype="float32").reshape(4, 4)
    tif = tmp_path / "p.tif"
    with rasterio.open(tif, "w", driver="GTiff", height=4, width=4, count=1, dtype="float32", crs="EPSG:4326",
                       transform=from_origin(0, 4, 1, 1), nodata=-99999) as dst:
        dst.write(arr, 1)
    adm2 = gpd.GeoDataFrame({"adm2_pcode": ["W", "E"]}, geometry=[box(0, 0, 2, 4), box(2, 0, 4, 4)], crs=4326)
    s = zonal_sums(tif, adm2)
    assert s["W"] == arr[:, :2].sum() and s["E"] == arr[:, 2:].sum()


def test_access_watch_flags_follow_fixed_thresholds():
    from thara.models.analytics import access_watch_frame
    months = pd.date_range("2026-01-01", periods=4, freq="MS")
    base = dict(adm1_id="SD01", name_en="X", health_attacks_6m=5.0, health_attacks_change_6m=0.4,
                aid_incidents_6m=3.0, hospital_access_60min_share=0.1)
    rows = [dict(geo_id="A", month=m, partners_change_6m=np.log(0.5), partners_health=0.0, **base) for m in months]
    rows += [dict(geo_id="B", month=m, partners_change_6m=0.0, partners_health=2.0,
                  **{**base, "health_attacks_6m": 1.0, "aid_incidents_6m": 0.0, "hospital_access_60min_share": 0.9})
             for m in months]
    rows += [dict(geo_id="C", month=m, partners_change_6m=np.nan, partners_health=np.nan,
                  **{**base, "health_attacks_6m": np.nan, "health_attacks_change_6m": np.nan, "aid_incidents_6m": np.nan})
             for m in months]
    w = access_watch_frame(pd.DataFrame(rows)).set_index("geo_id")
    assert w.loc["A", "n_flags"] == 5 and w.loc["A", "watch_level"] == "high"
    assert w.loc["B", "n_flags"] == 0 and w.loc["B", "watch_level"] == "low"
    assert w.loc["C", "n_signals_observed"] == 1 and w.loc["C", "watch_level"] == "insufficient evidence"


def _grid(n):
    W = np.zeros((n * n, n * n))
    for r in range(n):
        for c in range(n):
            i = r * n + c
            for dr, dc in ((0, 1), (1, 0)):
                if r + dr < n and c + dc < n:
                    j = (r + dr) * n + c + dc
                    W[i, j] = W[j, i] = 1
    return W


def test_lisa_detects_planted_hotspot_and_controls_false_positives():
    from thara.models.evaluation import local_morans_i
    rng = np.random.default_rng(0)
    W = _grid(12)
    x = rng.normal(0, 1, 144)
    hot = [r * 12 + c for r in range(4) for c in range(4)]
    x[hot] += 4
    x[50] = np.nan                                   # missing stays missing
    res = local_morans_i(x, W, permutations=499, seed=1)
    assert res.loc[50, "cluster"] == "no data" and np.isnan(res.loc[50, "local_i"])
    inner = [r * 12 + c for r in range(1, 3) for c in range(1, 3)]
    assert (res.loc[inner, "cluster"] == "High-High").all()
    assert res.loc[inner, "significant_fdr"].all()
    noise = local_morans_i(rng.normal(0, 1, 144), W, permutations=499, seed=2)
    assert noise.significant_fdr.sum() <= 2          # pure noise: FDR keeps false clusters rare


# ------------------------------------------------------------------ scheduler
@pytest.fixture
def tmp_data(tmp_path, monkeypatch):
    from thara.pipeline import scheduler as S
    monkeypatch.setattr(S, "lock_path", lambda: tmp_path / "pipeline.lock")
    monkeypatch.setattr(S, "status_path", lambda: tmp_path / "pipeline_status.json")
    return S


def test_pipeline_lock_is_exclusive_and_released(tmp_data):
    S = tmp_data
    with S.pipeline_lock():
        with pytest.raises(S.PipelineLocked):
            with S.pipeline_lock():
                pass
    assert not S.lock_path().exists()
    with S.pipeline_lock():          # re-acquirable after release
        pass


def test_stale_lock_is_broken(tmp_data):
    import json
    S = tmp_data
    S.lock_path().write_text(json.dumps({"holder": "x:1", "acquired_at": "2020-01-01T00:00:00+00:00"}))
    with S.pipeline_lock(stale_hours=6):
        pass


def test_run_once_records_failures_and_success(tmp_data):
    S = tmp_data

    def boom():
        raise RuntimeError("https://x.org/?key=SECRET")
    for _ in range(2):
        with pytest.raises(RuntimeError):
            S.run_once(boom)
    st = S.read_status()
    assert st["state"] == "failed" and st["consecutive_failures"] == 2
    assert st["last_error"] == "RuntimeError" and "SECRET" not in json_dumps(st)
    S.run_once(lambda: {"run_id": "abc"})
    st = S.read_status()
    assert st["state"] == "ok" and st["consecutive_failures"] == 0 and st["last_run_id"] == "abc"


def json_dumps(o):
    import json
    return json.dumps(o)


def test_schedule_time_and_backoff():
    from datetime import datetime, timezone

    from thara.pipeline.scheduler import backoff_minutes, next_daily_run
    now = datetime(2026, 12, 4, 10, 0, tzinfo=timezone.utc)
    assert next_daily_run("03:30", now) == datetime(2026, 12, 5, 3, 30, tzinfo=timezone.utc)
    assert next_daily_run("12:00", now) == datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)
    assert [backoff_minutes(k, 15) for k in (1, 2, 3)] == [15, 30, 60]
    assert backoff_minutes(20, 15) == 360


# ------------------------------------------------------------------ unfinished reporting periods
def test_unfinished_month_is_dropped(monkeypatch):
    from thara.normalize import common as C
    from thara.normalize.datasets import drop_unfinished_periods
    found = []
    monkeypatch.setattr(C, "record_quality", lambda *a, **k: found.append(a))
    df = pd.DataFrame({"reference_period_start": ["2026-11-01", "2026-12-01"],
                       "reference_period_end": ["2026-11-30", "2026-12-31"], "events": [338, 27]})
    out = drop_unfinished_periods(df, "2026-12-14T08:55:00+00:00", "hapi_conflict_events")
    assert out.events.tolist() == [338]
    assert found and "2026-12" in found[0][3]


def test_month_ending_on_retrieval_day_is_dropped_and_finished_month_kept(monkeypatch):
    from thara.normalize import common as C
    from thara.normalize.datasets import drop_unfinished_periods
    monkeypatch.setattr(C, "record_quality", lambda *a, **k: None)
    df = pd.DataFrame({"reference_period_start": ["2026-11-01", "2026-12-01"],
                       "reference_period_end": ["2026-11-30", "2026-12-31"], "events": [1, 2]})
    assert drop_unfinished_periods(df, "2026-12-31T10:00:00Z", "x").events.tolist() == [1]
    assert drop_unfinished_periods(df, "2027-01-01T00:30:00Z", "x").events.tolist() == [1, 2]
    assert drop_unfinished_periods(df, None, "x").events.tolist() == [1, 2]
