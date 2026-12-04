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
    leaked = q("""SELECT count(*) FROM observations WHERE dataset_id IN ('hapi_conflict_events','acled_events')
                  AND (attributes LIKE '%latitude%' OR attributes LIKE '%longitude%')""")[0][0]
    assert leaked == 0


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
