"""Unit tests for the crop-mask, crop-production and nutrition additions (no database)."""
import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

from thara.normalize import agri_nutrition as AN


# ------------------------------------------------------------------ ASAP crosswalk & aggregation
def _gdf(rows, crs=4326):
    import geopandas as gpd
    return gpd.GeoDataFrame(pd.DataFrame(rows), geometry=[r.pop("geom") for r in rows], crs=crs)


def test_asap_crosswalk_weights_by_cropland_in_overlap():
    import geopandas as gpd
    # one locality split evenly between two ASAP units; unit 1 is all cropland, unit 2 has none
    adm2 = gpd.GeoDataFrame({"adm2_pcode": ["SD99001"]}, geometry=[box(30.0, 12.0, 30.2, 12.1)], crs=4326)
    asap = gpd.GeoDataFrame({"asap2_id": [1, 2], "name2": ["a", "b"], "km2_tot": [1, 1], "km2_crop": [1, 0],
                             "km2_range": [0, 1]},
                            geometry=[box(30.0, 12.0, 30.1, 12.1), box(30.1, 12.0, 30.2, 12.1)], crs=4326)
    asap["km2_tot"] = asap.to_crs(AN.EQUAL_AREA).area / 1e6
    asap["km2_crop"] = asap.km2_tot * [1, 0]
    asap["km2_range"] = asap.km2_tot * [0, 1]
    cw = AN.asap_crosswalk(asap, adm2)
    assert cw.frac_of_adm2.sum() == pytest.approx(1, abs=1e-4)
    m = pd.DataFrame({"region_id": [1, 2], "month": pd.Timestamp("2025-08-01"), "value": [-1.0, 3.0],
                      "n_dekads": 3})
    loc = AN.to_localities(m, cw, "crop_km2")
    # only the cropland unit carries weight, so the locality value is its value, with full coverage
    assert loc.value.iloc[0] == pytest.approx(-1.0) and loc.coverage.iloc[0] == pytest.approx(1.0)
    loc_r = AN.to_localities(m, cw, "range_km2")
    assert loc_r.value.iloc[0] == pytest.approx(3.0)


def test_asap_locality_dropped_when_units_with_data_cover_too_little():
    cw = pd.DataFrame({"adm2_pcode": ["X", "X"], "asap2_id": [1, 2], "crop_km2": [10.0, 90.0]})
    m = pd.DataFrame({"region_id": [1], "month": pd.Timestamp("2025-08-01"), "value": [0.5], "n_dekads": 3})
    assert AN.to_localities(m, cw, "crop_km2").empty     # 10% coverage < ASAP_MIN_COVERAGE


def test_asap_monthly_aggregation_rules():
    d = pd.DataFrame({"region_id": 1, "date": pd.to_datetime(["2025-07-01", "2025-07-11", "2025-07-21",
                                                               "2025-08-01", "2025-08-11"]),
                      "value": [1.0, 2.0, 3.0, 10.0, 20.0]})
    mean = AN.asap_monthly(d, "mean").set_index("month").value
    assert mean[pd.Timestamp("2025-07-01")] == pytest.approx(2.0)
    sums = AN.asap_monthly(d, "sum").set_index("month").value
    assert sums[pd.Timestamp("2025-07-01")] == pytest.approx(6.0)
    assert np.isnan(sums[pd.Timestamp("2025-08-01")])       # incomplete month: no partial total
    last = AN.asap_monthly(d, "last").set_index("month").value
    assert last[pd.Timestamp("2025-07-01")] == pytest.approx(3.0)
    assert np.isnan(last[pd.Timestamp("2025-08-01")])       # last dekad not yet published


# ------------------------------------------------------------------ crop production
def test_staple_anomaly_needs_baseline_and_never_treats_missing_as_zero():
    rows = [("SD01", "sorghum", y, 100.0) for y in range(2015, 2020)] + [("SD01", "sorghum", 2020, 50.0)]
    rows += [("SD01", "millet", 2020, 1000.0)]               # millet reported only in 2020: no baseline
    prod = pd.DataFrame(rows, columns=["geo_id", "crop", "ag_year", "t"])
    a = AN.staple_production_anomaly(prod).set_index("ag_year")
    assert a.loc[2020, "log_anomaly"] == pytest.approx(np.log(0.5))   # millet excluded from the comparison
    assert a.loc[2020, "crops"] == "sorghum"
    assert np.isnan(a.loc[2016, "log_anomaly"])                       # only 1 baseline year


def test_crop_rows_map_only_current_boundary_sets():
    class R:
        def adm1(self, name):
            from thara.normalize.common import GeoMatch
            return GeoMatch("SD12", 1, "alias_exact", "SD12", 1.0) if name == "Gedaref" else GeoMatch(None, None,
                                                                                                    "unmatched")
    df = pd.DataFrame({"fnid": ["SD2020A112", "SD1990A112"], "admin_1": ["Gedaref", "Gedaref"], "value": [1, 2],
                       "indicator": "Quantity Produced", "product": "Sorghum", "period_date": "2021-10-31",
                       "season_name": "Main"})
    r = AN.crop_rows(df, R())
    assert r.geographic_id.iloc[0] == "SD12" and pd.isna(r.geographic_id.iloc[1])
    assert r.geographic_level.tolist() == ["adm1", "fewsnet_admin1_historical"]
    assert r.product_slug.iloc[0] == "sorghum"


# ------------------------------------------------------------------ nutrition
def test_parse_s3m_assigns_localities_to_the_following_state_row():
    hdr = ["Location", "Child : WHZ < -2", "Child : WHZ < -2", "Child : WHZ < -2"]
    kind = [None, "Proportion", "Proportion", "Proportion"]
    est = [None, "Estimate", "95%.LCL", "95%.UCL"]
    body = [["Dongola", 23.7, 18.7, 28.3], ["Halfa", 7.2, 3.3, 12.0], ["Northern State", 17.7, 15.5, 19.6],
            ["Kassala", 20.0, 15.0, 25.0], ["Kassala State", 19.0, 17.0, 21.0], ["Sudan", 14.1, 13.9, 14.3]]
    x = pd.DataFrame([hdr, kind, est] + body)
    d = AN.parse_s3m(x)
    d = d[d.indicator == "s3m_wasting_whz"].set_index("location")
    assert d.loc["Dongola", "state"] == "Northern" and d.loc["Halfa", "level"] == "adm2"
    assert d.loc["Kassala", "state"] == "Kassala"
    assert d.loc["Northern State", "level"] == "adm1" and d.loc["Sudan", "level"] == "adm0"
    assert (d.loc["Dongola", "lcl"], d.loc["Dongola", "ucl"]) == (18.7, 28.3)


def test_read_gam_sheet_skips_totals_and_keeps_pcodes(tmp_path):
    x = pd.DataFrame([[None, None, None, 3214780, 772235, 2442545],
                      ["State", "Pcode", "Locality", "U5 GAM", "U5 SAM", "U5 MAM"],
                      ["Al Gezira", "SD15037", "24 Al Gurashi", 50771, 12766, 38005],
                      ["Total", None, None, 50771, 12766, 38005]])
    p = tmp_path / "g.xlsx"
    x.to_excel(p, header=False, index=False)
    d = AN.read_gam_sheet(p)
    assert d.pcode.tolist() == ["SD15037"] and d.gam.iloc[0] == 50771


# ------------------------------------------------------------------ ACLED OAuth
def test_acled_token_uses_password_grant_and_never_puts_credentials_in_url(monkeypatch):
    from thara.ingest.connectors import others
    seen = {}

    def fake_post(url, data, headers=None, timeout=None):
        seen.update(url=url, data=data)
        return {"access_token": "tok", "token_type": "Bearer"}
    monkeypatch.setattr(others.http, "post_form_json", fake_post)
    assert others.acled_token("me@example.org", "pw") == "tok"
    assert seen["url"] == others.ACLED_TOKEN_URL and "pw" not in seen["url"]
    assert seen["data"]["grant_type"] == "password" and seen["data"]["client_id"] == "acled"


def test_credential_connectors_say_where_to_sign_up():
    from thara.ingest.connectors import others
    assert others.AcledApiConnector.required == ("acled_email", "acled_password")
    for cls in (others.AcledApiConnector, others.IPCApiConnector, others.EarthdataConnector):
        assert "https://" in cls.how_to
