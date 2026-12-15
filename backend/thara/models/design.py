"""Design matrix construction shared by the food-security, Bayesian and scenario models.

Missing-data policy (explicit, never silent):
  * Raw features are transformed, then standardised with TRAINING-fold statistics.
  * A missing value is set to 0 (= training mean) AND a per-domain missingness
    indicator is added, so the model estimates the effect of missing evidence
    instead of pretending the value was observed.
  * Every prediction records which domains were actually available.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

# domain → raw columns and transforms
DOMAINS: dict[str, list[tuple[str, str]]] = {
    "ipc_history": [("lag_phase3plus_share", "id"), ("lag_phase4plus_share", "id")],
    "spatial": [("neighbor_lag_phase3plus", "id")],
    # level-free spatial gradient (neighbours minus own previous share) for persistence-offset models
    "spatial_gradient": [("neighbor_gap_phase3plus", "id")],
    "environment": [("rain_season_pct", "pct_dev"), ("ndvi_season_pct", "pct_dev"), ("drought_persistence", "id")],
    "conflict": [("conflict_rate_6m", "log1p"), ("civilian_targeting_6m", "log1p")],
    "displacement": [("idp_share", "log1p")],
    "markets": [("sorghum_price_yoy", "id")],
    # state-level reported attacks on health care and aid workers (Insecurity Insight, 2016 →): tested as an
    # extra candidate domain in Model A; partner presence (3W) starts in 2024 and is too short to train on
    "health_access": [("health_attacks_6m", "log1p"), ("aid_incidents_6m", "log1p")],
}
# Round-level variables (lean_season, months_since_lag_ipc) are deliberately EXCLUDED: with only six IPC
# rounds (Apr-21, Apr-22, Jun-23, Apr-24, Sep-25, Feb-26) they are constant within a round and confounded
# with round-specific shocks — the only lean-season training round (Jun-23) coincides with the onset of the
# April-2023 war, so including them attributed the war shock to seasonality (rolling-origin fold 2024-04:
# Bayesian bias −0.24). Seasonality is therefore not identifiable from current IPC data.
ALWAYS: list[tuple[str, str]] = []


def transform(col: pd.Series, how: str) -> pd.Series:
    if how == "log1p":
        return np.log1p(col.clip(lower=0))
    if how == "pct_dev":
        return (col - 100.0) / 100.0
    return col.astype(float)


@dataclass
class Design:
    domains: list[str]
    means: dict = field(default_factory=dict)
    sds: dict = field(default_factory=dict)
    columns: list[str] = field(default_factory=list)

    def raw_columns(self) -> list[tuple[str, str]]:
        cols = []
        for d in self.domains:
            cols += DOMAINS[d]
        return cols + ALWAYS

    def fit(self, df: pd.DataFrame) -> "Design":
        for c, how in self.raw_columns():
            v = transform(df[c], how)
            self.means[c] = float(np.nanmean(v)) if v.notna().any() else 0.0
            sd = float(np.nanstd(v)) if v.notna().sum() > 1 else 1.0
            self.sds[c] = sd if sd > 1e-9 else 1.0
        self.columns = [c for c, _ in self.raw_columns()] + [f"missing_{d}" for d in self.domains
                                                              if d != "ipc_history"]
        return self

    def transform(self, df: pd.DataFrame) -> pd.DataFrame:
        X = pd.DataFrame(index=df.index)
        for c, how in self.raw_columns():
            v = (transform(df[c], how) - self.means[c]) / self.sds[c]
            X[c] = v.fillna(0.0)
        for d in self.domains:
            if d == "ipc_history":
                continue
            X[f"missing_{d}"] = df[[c for c, _ in DOMAINS[d]]].isna().all(axis=1).astype(float)
        return X[self.columns]

    def availability(self, df: pd.DataFrame) -> list[dict]:
        out = []
        for _, r in df.iterrows():
            out.append({d: bool(r[[c for c, _ in DOMAINS[d]]].notna().any()) for d in self.domains})
        return out


def completeness(avail: list[dict]) -> np.ndarray:
    return np.array([np.mean(list(a.values())) for a in avail])


def observation_status(c: float) -> str:
    if c >= 0.99:
        return "well_observed"
    if c >= 0.66:
        return "partially_observed"
    if c >= 0.34:
        return "poorly_observed"
    return "not_sufficiently_observed"
