"""Model tests: optimiser (synthetic), forecasting features, Bayesian sampler (real panel)."""
import numpy as np
import pandas as pd
import pytest

from thara.features.build import apply_publication_lag
from thara.models import optimization as G
from thara.models import prices as P

from .conftest import needs_db


# ------------------------------------------------------------------ Model G (synthetic needs)
@pytest.fixture
def fake_needs(monkeypatch):
    d = pd.DataFrame({
        "geo_id": ["A", "B", "C"], "ps": pd.Timestamp("2026-02-01"), "analysis": "Jan 2026",
        "p3": [1000.0, 5000.0, 2000.0], "p4": [0.0, 1000.0, 2000.0], "p5": [0.0, 0.0, 500.0],
        "name_en": ["a", "b", "c"], "adm1_name": ["s", "s", "s"],
        "lon": [37.2, 30.0, 25.0], "lat": [19.6, 15.0, 13.0],
    })
    d["need"] = d[["p3", "p4", "p5"]].sum(axis=1)
    monkeypatch.setattr(G, "load_needs", lambda source="ipc_latest_current": d.copy())
    return d


def test_optimiser_respects_budget_and_bounds(fake_needs):
    r = G.solve({"budget_usd": 100_000, "hubs": [{"name": "h", "lon": 37.2, "lat": 19.6}]})
    assert r["status"] == "optimal"
    assert r["budget_used_usd"] <= 100_000 + 1e-6
    for a in r["allocations"]:
        assert -1e-6 <= a["allocated_people"] <= a["need"] * a["accessible_fraction"] + 1e-6
    assert r["data_nature"] == "hypothetical_scenario"
    assert "assumptions" in r and r["assumptions"]["budget_usd"] == 100_000


def test_optimiser_equity_equalises_coverage(fake_needs):
    r = G.solve({"budget_usd": 100_000, "objective": "equity"})
    cov = [a["coverage_of_need"] for a in r["allocations"]]
    assert min(cov) == pytest.approx(r["equity_min_coverage"], abs=1e-3)  # outputs rounded to 4 dp


def test_optimiser_budget_sensitivity_monotone(fake_needs):
    r = G.solve({"budget_usd": 100_000})
    s = sorted(r["budget_sensitivity"], key=lambda x: x["budget_factor"])
    people = [x["people_assisted"] for x in s]
    assert people == sorted(people)


def test_optimiser_accessibility_caps_allocation(fake_needs):
    r = G.solve({"budget_usd": 10**9, "default_accessible_fraction": 0.5})
    for a in r["allocations"]:
        assert a["coverage_of_need"] == pytest.approx(0.5, abs=1e-6)


# ------------------------------------------------------------------ features: no look-ahead
def test_publication_lag_only_carries_forward():
    m = pd.DataFrame({"geo_id": "X", "month": pd.date_range("2025-01-01", periods=6, freq="MS"),
                      "rain_1m_pct": [100, np.nan, np.nan, np.nan, 80, np.nan]})
    out = apply_publication_lag(m)
    v = out.rain_1m_pct.tolist()
    assert v[1] == 100 and v[2] == 100           # carried forward ≤ 2 months
    assert np.isnan(v[3])                         # never beyond the limit
    assert v[4] == 80 and v[5] == 80              # never backwards


# ------------------------------------------------------------------ Model E backtest
def test_price_backtest_uses_only_past():
    idx = pd.date_range("2015-01-01", periods=72, freq="MS")
    y = pd.Series(np.log(100) + np.cumsum(np.random.default_rng(0).normal(0.02, 0.05, 72)), index=idx)
    bt = P.backtest(y, models=("naive",), n_origins=6)
    assert not bt.empty
    assert set(bt.h) <= set(range(1, 7))
    # naive forecast error at h equals y[origin] − y[origin+h]
    row = bt.iloc[0]
    o = y.index.get_loc(row.origin)
    assert row.err == pytest.approx(y.iloc[o] - y.iloc[o + int(row.h)])


# ------------------------------------------------------------------ Model B on the real panel
@needs_db
def test_gibbs_sampler_produces_valid_predictive():
    from thara.models import bayes as B
    from thara.storage import db
    with db.session(read_only=True) as con:
        panel = con.execute("SELECT * FROM model_panel").df()
    train = panel[panel.lag_phase3plus_share.notna()].reset_index(drop=True)
    m = B.HierarchicalGibbs(n_iter=600, burn=200, thin=2).fit(train, "phase3plus_share")
    draws = m.predictive(train.head(20), seed=1)
    assert draws.shape == (200, 20)
    assert np.isfinite(draws).all() and (draws >= 0).all() and (draws <= 1).all()
    cs = m.coef_summary()
    assert {"term", "mean", "q05", "q95"} <= set(cs.columns)
    assert (cs.q05 <= cs.q95).all()


@needs_db
def test_scenario_excludes_localities_without_population():
    """A locality with unknown population must be reported as excluded, never counted as 0 people."""
    from thara.models.scenarios import simulate
    r = simulate({"rainfall_change_pct": -30}, None)
    nat = r["national_additional_people_phase3plus"]
    missing = nat["localities_excluded_no_population"]
    for loc in r["localities"]:
        if loc["geo_id"] in missing:
            assert loc["additional_people_phase3plus_median"] is None
    assert nat["q05"] <= nat["median"] <= nat["q95"]
