# Model F — Displacement pressure and vulnerability

`backend/thara/models/analytics.py::model_f_displacement`

A **descriptive** index, not a prediction. For each locality, it is the mean of available percentile ranks of:

* IDPs as a share of the pre-war COD-PS baseline population (IOM DTM, latest month);
* conflict events per 100k population over the last 6 months;
* the seasonal rainfall deficit;
* the latest IPC Phase 3+ share.

The number of components used is stored and shown. An index built from fewer components is less reliable.
Receiving-pressure classes come from the IDP share: < 5%, 5–20%, 20–50%, ≥ 50%. The map uses finer bins, up to ≥ 100%.
Shares above 100% are possible because the denominator is the pre-war population.

**Validation.** Spearman correlation between log(1 + IDP share) and the next change in Phase 3+ share is
**ρ = −0.015, p = 0.72, n = 568**. Displacement level has no detectable predictive association with IPC change, consistent with
its near-zero coefficient in Model B. The index ranks localities relative to each other and has no absolute meaning.

**Privacy.** Figures are aggregated to locality. No site-level (camp or gathering point), household or personal data is stored.

**Limitations.** DTM operations measure different populations: displacement since April 2023 versus the protracted
Darfur caseload. Their coverage overlaps, so national totals by operation are shown separately and never summed.
