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
| 2024-04 | 0.66 | 0.32 | 0.32 | 0.54 |
| 2025-09 | 0.62 | 0.39 | 0.39 | 0.44 |
| 2026-02 | 0.64 | 0.16 | 0.16 | 0.13 |

All permutation p-values ≤ 0.004. Model B residuals are those of v1.1 (with the spatial round shock).

**Findings.** Food insecurity is strongly spatially clustered, and clustering rose after the war began. *Changes*
cluster too: neighbouring localities deteriorate together, which justifies the neighbour-gap feature. Model B v1.0
kept **more** residual autocorrelation than persistence (0.44–0.52). v1.1 adds a spatially structured round shock;
its residual I fell to 0.44 and 0.13 in the two later folds and is unchanged in 2024-04, the round with only 96
assessed localities.

## Local Moran's I (LISA)

Local Moran's I per locality and round (Anselin 1995), with the same row-standardised rook weights. Significance
uses **conditional permutation** (999 draws of the neighbours' values from the other localities, holding the
locality's own value fixed), with a one-sided pseudo p-value in the direction of the statistic. Clusters are
High-High, Low-Low, High-Low and Low-High at p < 0.05. Because about 190 tests run at once, about 5% would be
"significant" by chance, so Benjamini–Hochberg **q-values** are reported too. Missing values and localities without
an observed neighbour get no statistic; they are never imputed. Stored in `art_model_c_lisa`.

| Round | Quantity | Tests | p < 0.05 | FDR q < 0.05 | High-High | Low-Low |
|---|---|---|---|---|---|---|
| 2025-09 | Phase 3+ share | 188 | 74 | 47 | 29 | 38 |
| 2025-09 | change since previous round | 188 | 49 | 8 | 21 | 23 |
| 2026-02 | Phase 3+ share | 187 | 79 | 48 | 36 | 39 |
| 2026-02 | change since previous round | 187 | 28 | **0** | 9 | 13 |

All rounds are in `docs/generated/model_metrics.md`. *Levels* form robust clusters: Darfur and South Kordofan
High-High, the north and east Low-Low. *Changes* cluster much less reliably: in the latest round none of the 28
localities at p < 0.05 survives FDR correction (about 9 would be expected by chance). Read the change map as
exploratory.

**Use in the product.** Neighbour features feed Models A and B. The Moran's I table appears on the Models page.
The map offers two LISA layers (level and change, latest round). The header states how many localities are
significant before and after FDR correction, and the tooltip gives p and q. Leave-one-state-out validation tests
spatial transfer.

**Limitations.** Adjacency ignores travel time and front lines. The map colours clusters at p < 0.05 and leaves
the FDR distinction to the header and tooltip. LISA describes similarity to neighbours; it is not a hotspot
classification and says nothing about causes.
