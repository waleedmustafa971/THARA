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
