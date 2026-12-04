"""MODEL G – Hypothetical food-assistance allocation (linear programming, HiGHS).

ALL OPERATIONAL INPUTS ARE HYPOTHETICAL. THARA has no data on actual stocks,
pipeline, delivery capacity, routes or access, and never invents them. Users
supply budget, costs, hubs and accessibility; defaults are illustrative only and
are returned with the result as explicit assumptions.

Decision: x_i = people assisted in locality i (monthly ration).
Need:     N_i = people in IPC Phase 3+ (latest IPC current analysis, or a model
          estimate if the user chooses the model source).
Severity weight: w_i = (1·P3 + 2·P4 + 4·P5) / (P3+P4+P5)  (user-adjustable).
Objectives:
  * "efficiency": max Σ w_i x_i
  * "equity":     max t  s.t.  x_i ≥ t · N_i  (max–min coverage; then efficiency tie-break)
Constraints:  0 ≤ x_i ≤ a_i N_i  (a_i = assumed accessible fraction),
              Σ c_i x_i ≤ B       (c_i = ration cost + transport cost · distance to nearest hub),
              x_i ≥ m · a_i N_i   (optional minimum coverage floor, if feasible).
Sensitivity: dual value of the budget constraint (marginal benefit per currency unit)
and allocation under ±20% budget.
"""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from thara.storage import db

DEFAULT_ASSUMPTIONS = {
    "budget_usd": 50_000_000,
    "ration_cost_usd_per_person": 25.0,       # illustrative monthly ration cost
    "transport_cost_usd_per_person_per_100km": 1.5,
    "hubs": [{"name": "Port Sudan (hypothetical hub)", "lon": 37.22, "lat": 19.62}],
    "default_accessible_fraction": 1.0,
    "accessible_fraction_overrides": {},      # {geo_id: fraction}
    "min_coverage_floor": 0.0,
    "severity_weights": {"phase3": 1.0, "phase4": 2.0, "phase5": 4.0},
    "objective": "efficiency",
    "need_source": "ipc_latest_current",
}


def _haversine_km(lon1, lat1, lon2, lat2):
    lon1, lat1, lon2, lat2 = map(np.radians, (lon1, lat1, lon2, lat2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 6371 * 2 * np.arcsin(np.sqrt(a))


def load_needs(source: str = "ipc_latest_current") -> pd.DataFrame:
    with db.session(read_only=True) as con:
        t = con.execute("""SELECT t.geo_id, t.ps, t.analysis, t.ipc_phase3_population p3, t.ipc_phase4_population p4,
                                  t.ipc_phase5_population p5, g.name_en, g.adm1_name, g.centroid_lon lon, g.centroid_lat lat
                           FROM ipc_targets t JOIN geo_units g ON g.geo_id = t.geo_id
                           WHERE t.validity = 'current'""").df()
        if source == "ipc_latest_projection":
            t = con.execute("""SELECT t.geo_id, t.ps, t.analysis, t.ipc_phase3_population p3, t.ipc_phase4_population p4,
                                      t.ipc_phase5_population p5, g.name_en, g.adm1_name, g.centroid_lon lon,
                                      g.centroid_lat lat
                               FROM ipc_targets t JOIN geo_units g ON g.geo_id = t.geo_id
                               WHERE t.validity <> 'current'""").df()
    t = t.sort_values("ps").groupby("geo_id").tail(1)
    t["need"] = t[["p3", "p4", "p5"]].sum(axis=1)
    return t[t.need > 0].reset_index(drop=True)


def solve(assumptions: dict | None = None) -> dict:
    A = {**DEFAULT_ASSUMPTIONS, **(assumptions or {})}
    d = load_needs(A["need_source"])
    sw = A["severity_weights"]
    d["weight"] = (sw["phase3"] * d.p3 + sw["phase4"] * d.p4 + sw["phase5"] * d.p5) / d.need
    hubs = A["hubs"]
    dist = np.min([_haversine_km(d.lon.values, d.lat.values, h["lon"], h["lat"]) for h in hubs], axis=0)
    d["distance_km_to_hub"] = dist
    d["cost_per_person"] = A["ration_cost_usd_per_person"] + A["transport_cost_usd_per_person_per_100km"] * dist / 100
    acc = A["accessible_fraction_overrides"]
    d["accessible_fraction"] = [float(acc.get(g, A["default_accessible_fraction"])) for g in d.geo_id]
    ub = d.accessible_fraction * d.need
    n = len(d)

    def _lp(budget):
        if A["objective"] == "equity":
            # variables [x_1..x_n, t]; maximise t then (second stage) efficiency
            c = np.zeros(n + 1)
            c[-1] = -1
            A_ub = [np.append(d.cost_per_person.values, 0)]
            b_ub = [budget]
            for i in range(n):
                row = np.zeros(n + 1)
                row[i], row[-1] = -1, ub[i]          # t·ub_i − x_i ≤ 0 (coverage of accessible need)
                A_ub.append(row)
                b_ub.append(0)
            bounds = [(0, u) for u in ub] + [(0, 1)]
            r1 = linprog(c, A_ub=np.array(A_ub), b_ub=b_ub, bounds=bounds, method="highs")
            if not r1.success:
                return r1, None
            t = r1.x[-1]
            lb = t * ub * (1 - 1e-9)
            r = linprog(-d.weight.values, A_ub=[d.cost_per_person.values], b_ub=[budget],
                        bounds=list(zip(lb, ub)), method="highs")
            return r, t
        lb = A["min_coverage_floor"] * ub
        if (lb * d.cost_per_person).sum() > budget:
            lb = np.zeros(n)  # floor infeasible under budget → reported
        r = linprog(-d.weight.values, A_ub=[d.cost_per_person.values], b_ub=[budget], bounds=list(zip(lb, ub)),
                    method="highs")
        return r, None

    res, t = _lp(A["budget_usd"])
    if not res.success:
        return {"status": "infeasible", "message": res.message, "assumptions": A}
    d["allocated_people"] = res.x
    d["coverage_of_need"] = d.allocated_people / d.need
    d["cost_usd"] = d.allocated_people * d.cost_per_person
    dual = -res.ineqlin.marginals[0] if hasattr(res, "ineqlin") and res.ineqlin is not None else None
    sens = []
    for f in (0.8, 0.9, 1.1, 1.2):
        r2, _ = _lp(A["budget_usd"] * f)
        if r2.success:
            sens.append({"budget_factor": f, "people_assisted": float(r2.x[:n].sum()),
                         "weighted_benefit": float(d.weight.values @ r2.x[:n])})
    floor_note = None
    if A["min_coverage_floor"] > 0 and (A["min_coverage_floor"] * ub * d.cost_per_person).sum() > A["budget_usd"]:
        floor_note = "Minimum coverage floor infeasible under the budget; floor dropped."
    return {
        "status": "optimal", "data_nature": "hypothetical_scenario",
        "objective": A["objective"], "equity_min_coverage": t,
        "total_need_people": float(d.need.sum()), "people_assisted": float(d.allocated_people.sum()),
        "budget_used_usd": float(d.cost_usd.sum()), "weighted_benefit": float(-res.fun) if t is None else None,
        "budget_shadow_price_benefit_per_usd": dual, "budget_sensitivity": sens, "notes": floor_note,
        "need_basis": f"IPC Phase 3+ population, {A['need_source']} (analyses: "
                      f"{', '.join(sorted(d.analysis.astype(str).unique()))})",
        "allocations": json.loads(d[["geo_id", "name_en", "adm1_name", "need", "weight", "accessible_fraction",
                                     "distance_km_to_hub", "cost_per_person", "allocated_people", "coverage_of_need",
                                     "cost_usd"]].round(4).to_json(orient="records")),
        "assumptions": A,
        "warning": "Hypothetical decision-support exercise. Costs, hubs, budget and access are user/illustrative "
                   "assumptions, not real operational data.",
    }
