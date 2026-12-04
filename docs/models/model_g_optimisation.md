# Model G — Constrained aid allocation (hypothetical)

`backend/thara/models/optimization.py` · API `POST /api/v1/optimization/run` · page *Aid Optimization*

> A decision-support **exercise**. Costs, hubs, budget and access are illustrative assumptions, not operational data.
> The output is labelled `hypothetical_scenario`. No convoy routes or facility locations are used or produced.

## Formulation

Decision variable x_i is the number of people assisted in locality *i*. N_i is the locality's Phase 3+ population,
and w_i = (1·P3 + 2·P4 + 4·P5) / (P3 + P4 + P5) is its severity weight (weights adjustable).

```
efficiency:  maximise Σ w_i x_i
equity:      maximise t subject to x_i ≥ t·N_i, then (stage 2) maximise Σ w_i x_i with t fixed at t*
subject to   Σ c_i x_i ≤ B,   c_i = ration + transport_per_100km × distance_i / 100
             0 ≤ x_i ≤ a_i N_i               (a_i = assumed accessible fraction)
             x_i ≥ m · a_i N_i               (optional minimum-coverage floor; dropped with a note if infeasible)
```

Need is the IPC Phase 3+ population from the latest current analysis (or projection) per locality. It is official
data, aggregated. Distance is the great-circle distance from the nearest hub (default: one hypothetical hub at Port Sudan).
Solved with HiGHS via `scipy.optimize.linprog`.

## Outputs

Allocation per locality, total people assisted, weighted benefit, the **budget shadow price** (LP dual) and a
sensitivity table at budget × 0.8 / 0.9 / 1.1 / 1.2. Every assumption is echoed back. When the coverage floor is
infeasible for the budget, the solver says so and returns no silent relaxation.

## Example with default assumptions

USD 50M budget, USD 25 per person ration, 1.5 per 100 km.

* Need: 18.83M people in Phase 3+ (IPC Jan 2026 and Sep 2025 current analyses).
* Efficiency: 1.47M people assisted (7.8% of need); shadow price 0.038 weighted beneficiaries per USD.
* Budget ±20%: 1.20M – 1.73M people.
* Equity (max-min): every locality reaches at least 6.6% coverage, with 1.24M people in total.
  This is the efficiency–equity trade-off made explicit.

**Limitations.** Linear costs, one commodity, no time dimension, no capacity or security constraints beyond a
user-set accessible fraction. It is not a logistics model.
