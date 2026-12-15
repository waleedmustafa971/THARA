"""Integration tests on the built database: provenance, missing-data rules, IPC handling, ethics."""
import json

import pytest

from thara.registry.sources import DATASETS
from thara.storage import db

from .conftest import needs_db

pytestmark = needs_db


def q(sql, params=None):
    with db.session(read_only=True) as con:
        return con.execute(sql, params or []).fetchall()


def test_every_observation_has_provenance():
    assert q("SELECT count(*) FROM observations WHERE source_url IS NULL OR dataset_id IS NULL "
             "OR retrieval_date IS NULL OR processing_version IS NULL")[0][0] == 0


def test_every_observation_has_explicit_missingness_and_nature():
    assert q("SELECT count(*) FROM observations WHERE missingness_status IS NULL OR data_nature IS NULL")[0][0] == 0


def test_missing_values_are_never_stored_as_observed():
    assert q("SELECT count(*) FROM observations WHERE value IS NULL AND missingness_status = 'observed'")[0][0] == 0


def test_ipc_not_analysed_units_have_no_values():
    n_na, n_val = q("""SELECT count(*), count(value) FROM observations
                       WHERE dataset_id='ipc_sdn' AND missingness_status='not_analysed'""")[0]
    assert n_na > 0 and n_val == 0


def test_ipc_partial_projection_share_uses_classified_population():
    # Jan 2026 first projection: 5.57M in Phase 3+ out of 8.29M classified (IPC 'all' row = 47.5M total)
    r = q("""SELECT value FROM observations WHERE dataset_id='ipc_sdn' AND geographic_level='adm0'
             AND indicator='ipc_phase3plus_share' AND json_extract_string(attributes,'$.analysis')='Jan 2026'
             AND json_extract_string(attributes,'$.validity_period')='first projection'""")
    assert r and r[0][0] == pytest.approx(5574078 / 8289610, abs=0.002)


def test_shares_within_unit_interval():
    assert q("SELECT count(*) FROM observations WHERE unit='share (0-1)' AND (value < 0 OR value > 1.0001)")[0][0] == 0


def test_official_phase_only_from_current_period_features():
    rows = q("""SELECT DISTINCT json_extract_string(attributes,'$.validity_period') FROM observations
                WHERE indicator='ipc_area_phase_official'""")
    assert {r[0] for r in rows} == {"current"}


def test_derived_phase_is_labelled_derived():
    assert q("""SELECT count(*) FROM observations WHERE indicator='ipc_area_phase_derived'
                AND data_nature <> 'derived'""")[0][0] == 0


def test_model_predictions_are_labelled_model_estimates():
    natures = {r[0] for r in q("SELECT DISTINCT data_nature FROM model_predictions")}
    assert natures == {"model_estimate"}


def test_ipc_targets_have_no_zero_from_unanalysed_units():
    # every target row must have a positive classified population
    assert q("SELECT count(*) FROM ipc_targets WHERE pop_analyzed IS NULL OR pop_analyzed <= 0")[0][0] == 0


def test_no_event_coordinates_stored():
    cols = {r[0] for r in q("SELECT column_name FROM information_schema.columns WHERE table_name='observations'")}
    assert not ({"latitude", "longitude", "lat", "lon"} & cols)
    leaked = q("""SELECT count(*) FROM observations WHERE dataset_id IN ('hapi_conflict_events','acled_events','sudan_shahid_verified',
                                     'insecurity_insight_sdn','ocha_3w_sdn')
                  AND (attributes LIKE '%latitude%' OR attributes LIKE '%longitude%')""")[0][0]
    assert leaked == 0


def test_sudan_shahid_snapshot_holds_only_aggregates_without_acled():
    from thara.storage import raw
    s = raw.latest_snapshot("sudan_shahid_verified")
    if s is None:
        pytest.skip("Sudan Shahid not ingested")
    rows = json.loads(s.files()[0].read_text(encoding="utf-8"))
    assert rows and set(rows[0]) == {"month", "adm2_pcode", "province", "source", "incidents"}
    assert not any(r["source"].lower() == "acled" for r in rows)
    # every incident is counted once nationally, whether or not it fell inside a locality
    total = q("""SELECT sum(value) FROM observations WHERE dataset_id='sudan_shahid_verified'
                 AND geographic_level='adm0'""")[0][0]
    assert total == sum(r["incidents"] for r in rows if r["month"] < s.manifest["retrieved_at"][:7])


def test_partner_presence_is_zero_filled_only_in_covered_months():
    months, units = q("""SELECT count(DISTINCT reporting_period_start), count(DISTINCT geographic_id)
                         FROM observations WHERE dataset_id='ocha_3w_sdn' AND indicator='partners_all'""")[0]
    n = q("SELECT count(*) FROM observations WHERE dataset_id='ocha_3w_sdn' AND indicator='partners_all'")[0][0]
    assert units == q("SELECT count(*) FROM geo_units WHERE level=2")[0][0] and n == months * units
    first = q("""SELECT min(reporting_period_start) FROM observations WHERE dataset_id='ocha_3w_sdn'""")[0][0]
    assert q("SELECT count(*) FROM features_adm2_monthly WHERE month < ? AND partners_all IS NOT NULL",
             [first])[0][0] == 0


def test_health_access_shares_are_fractions_and_populations_plausible():
    assert q("""SELECT count(*) FROM observations WHERE dataset_id='heigit_health_access_sdn'
                AND (value < 0 OR value > 1)""")[0][0] == 0
    wp, cod = q("""SELECT (SELECT value FROM observations WHERE dataset_id='worldpop_sdn' AND geographic_level='adm0'
                           AND year(reporting_period_start)=2025),
                          (SELECT sum(population) FROM geo_units WHERE level=2)""")[0]
    assert 0.7 < wp / cod < 1.5  # national totals agree; the disagreement is in the distribution


def test_access_watch_never_reads_as_a_forecast():
    rows = q("SELECT DISTINCT watch_level FROM art_model_i_access_watch")
    assert {r[0] for r in rows} <= {"high", "watch", "low", "insufficient evidence"}
    kind, = q("SELECT family FROM model_versions WHERE model_id='model_i_access_watch'")[0]
    assert kind == "descriptive_index"


def test_credentialed_sources_are_optional_and_documented():
    for s in DATASETS:
        if s.access == "credentials":
            assert not s.enabled, f"{s.dataset_id} must not run without credentials by default"
            assert s.limitations


def test_primary_models_beat_their_baseline():
    """A model marked primary must not be worse than persistence on the selection metric."""
    import pandas as pd
    with db.session(read_only=True) as con:
        cv = con.execute("SELECT * FROM art_model_a_cv_summary WHERE split_strategy='rolling_origin'").df()
        prim = con.execute("SELECT model_id FROM model_versions WHERE status='primary' "
                           "AND family='food_security_forecast'").df()
    base = cv.loc[cv.model == "baseline_persistence", "mae"].iloc[0]
    for mid in prim.model_id:
        name = mid.replace("model_a_", "")
        row = cv[cv.model == name]
        assert not row.empty and row.mae.iloc[0] <= base + 1e-12, f"{mid} is primary but worse than persistence"
    assert isinstance(cv, pd.DataFrame)


def test_raw_snapshots_have_checksums():
    from thara.storage import raw
    for ds in ("ipc_sdn", "wfp_food_prices_sdn", "cod_ab_sdn"):
        s = raw.latest_snapshot(ds)
        assert s is not None
        for f in s.manifest["files"]:
            assert len(f.get("sha256", "")) == 64
            assert f.get("url", "").startswith("http")


def test_manifest_json_is_valid():
    from thara.storage import raw
    s = raw.latest_snapshot("ipc_sdn")
    json.dumps(s.manifest)


# ------------------------------------------------------------------ crop mask, production, nutrition (2026-12-05)
def test_nutrition_caseloads_are_planning_figures_and_survey_is_observed():
    assert q("""SELECT count(*) FROM observations WHERE dataset_id='unicef_gam_caseload_sdn'
                AND data_nature <> 'planning_figure'""")[0][0] == 0
    assert q("""SELECT count(*) FROM observations WHERE dataset_id='s3m_ii_sdn_2018'
                AND (data_nature <> 'observed' OR reporting_period_start <> DATE '2018-01-01')""")[0][0] == 0


def test_s3m_estimates_lie_inside_their_intervals():
    bad = q("""SELECT count(*) FROM observations WHERE dataset_id='s3m_ii_sdn_2018' AND value IS NOT NULL AND NOT (
                 json_extract(attributes,'$.ci95_low')::DOUBLE <= value + 1e-9 AND
                 value <= json_extract(attributes,'$.ci95_high')::DOUBLE + 1e-9)""")[0][0]
    assert bad == 0


def test_crop_production_only_current_boundaries_get_pcodes():
    rows = q("""SELECT DISTINCT json_extract_string(attributes,'$.boundary_set') FROM observations
                WHERE dataset_id='fewsnet_crop_production_sdn' AND geographic_id IS NOT NULL""")
    assert {r[0] for r in rows} <= {"SD2013", "SD2014", "SD2020"}
    # pre-2011 rows (which include South Sudan) never carry a current p-code
    assert q("""SELECT count(*) FROM observations WHERE dataset_id='fewsnet_crop_production_sdn'
                AND geographic_id IS NOT NULL AND year(observation_date) < 2013""")[0][0] == 0


def test_unreported_crop_statistics_are_missing_not_zero():
    assert q("""SELECT count(*) FROM observations WHERE dataset_id='fewsnet_crop_production_sdn'
                AND json_extract_string(attributes,'$.status') <> 'Collected' AND value IS NOT NULL""")[0][0] == 0


def test_cropland_indicators_are_satellite_estimates_at_locality_level():
    rows = q("""SELECT DISTINCT data_nature, geographic_level FROM observations WHERE dataset_id='asap_cropland_sdn'
                AND indicator LIKE 'asap_%'""")
    assert rows and set(rows) == {("satellite_estimate", "adm2")}


def test_cereal_feature_is_never_available_before_publication():
    # production for agricultural year Y may only be used from April of Y+1
    assert q("""SELECT count(*) FROM features_adm2_monthly WHERE cereal_prod_anom IS NOT NULL
                AND month < make_date(CAST(cereal_prod_year AS INTEGER) + 1, 4, 1)""")[0][0] == 0
