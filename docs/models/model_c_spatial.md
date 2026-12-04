# Model C — Spatial dependence

`backend/thara/models/analytics.py::model_c_spatial`

Global Moran's I per IPC round, using a row-standardised shared-border adjacency of the 189 localities, with a
999-permutation test. It is computed on:

* the Phase 3+ share (level),
* its change since the previous round,
* out-of-fold residuals of persistence and of Model B.

| Round | I (level) | I (change) | I (persistence residual) | I (Model B residual) |
|---|---|---|---|---|
| 2021-04 | 0.35 | – | – | – |
| 2022-04 | 0.41 | 0.13 | – | – |
| 2023-06 | 0.59 | 0.46 | – | – |
| 2024-04 | 0.66 | 0.32 | 0.32 | 0.52 |
| 2025-09 | 0.62 | 0.39 | 0.39 | 0.51 |
| 2026-02 | 0.64 | 0.16 | 0.16 | 0.44 |

All permutation p-values ≤ 0.004.

**Findings.** Food insecurity is strongly spatially clustered, and clustering rose after the war began. *Changes*
cluster too: neighbouring localities deteriorate together, which justifies the neighbour-gap feature. Model B's
residuals keep **more** spatial autocorrelation than persistence. Its upward bias is spatially structured, and an
explicit spatial random effect is the main recommended improvement.

**Use in the product.** Neighbour features feed Models A and B. The Moran's I table appears on the Models page.
Leave-one-state-out validation tests spatial transfer.

**Limitations.** Moran's I is global. Local indicators (LISA) are not implemented. Adjacency ignores travel
time and front lines.
