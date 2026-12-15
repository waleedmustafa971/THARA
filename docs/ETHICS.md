# Ethics, interpretation and data protection

THARA concerns a population living through war, mass displacement and famine conditions. The rules below are
enforced in code and covered by tests where possible (`backend/tests/test_data_integrity.py`, `test_api.py`,
and the Playwright suite).

## Interpretation

1. **Model outputs are never IPC classifications.** Every model output is stored as `model_estimate` or `model_forecast`.
   Each API response and every page that shows model output carries a disclaimer. Model layers use a blue
   probability scale. IPC phase colours appear **only** on official IPC data.
2. **THARA never declares famine.** Famine (IPC Phase 5 area classification) can be classified only by the IPC,
   through its Famine Review Committee. THARA reports model *probabilities* of thresholds such as P(Phase 4+ share ≥ 20%)
   and states that these cannot establish famine. The famine-risk endpoint and page include this text, and a test
   checks for it.
3. **Official, derived, model and hypothetical values are never mixed.** `data_nature` is stored per value and shown as a badge.
   THARA's own 20%-rule phase is labelled `derived`, distinct from the official IPC area phase.
4. **Models worse than their baseline are not presented as improvements.** Persistence stays the primary share forecast,
   because no candidate beats it in temporal validation. IPC's own projections outperform every THARA model, and the
   documentation says so.
5. **Uncertainty is always shown.** Intervals, probabilities (never displayed as exactly 0 or 1), data completeness and the
   locality's observation status sit next to every estimate. Interval calibration is measured and documented
   (and corrected where possible: conformal price intervals, spatially correlated Model B uncertainty).
6. **Missing is not zero.** Not-analysed areas are hatched and labelled "No data — not zero". Missing inputs are flagged,
   never silently imputed (see [DATA.md](DATA.md#missing-data-policy)).

## Sensitive data

* **No personal or household data** is collected or stored. All humanitarian figures are aggregated to locality or above.
* **No facility-level information** (health facilities, warehouses, distribution points, camps or sites) and
  **no convoy or movement data**. OpenStreetMap and site-level DTM data are deliberately not ingested.
* **No precise event locations.** Conflict data comes from ACLED's public locality-month aggregates (via HDX HAPI). The
  optional ACLED connector aggregates event points to locality-month **before storage** and drops coordinates. The observation
  schema has no coordinate columns, and a test asserts that no conflict observation carries coordinates in its attributes.
* **Health and access data are aggregates only.** HeiGIT's accessibility indicators are derived from OpenStreetMap
  facilities and roads, but THARA ingests only the per-locality population shares within each travel-time band,
  never facility points or routes. Insecurity Insight publishes state and month only; OCHA 3W rows are reduced to
  counts of organisations per locality-month and cluster group, and organisation names are not stored.
* **Access signals are not forecasts.** Model I counts warning signals with thresholds fixed in advance. No public
  series measures health or humanitarian access, so it cannot be validated as a forecast and is labelled `derived`.
* **The aid optimiser uses only hypothetical logistics** (a user-set hub, costs and accessible fractions). It does not
  produce routes.
* The only point locations THARA returns are **WFP's published market locations** (`/markets/prices`). They are public
  marketplaces, not humanitarian operations. Map layers are aggregated to locality.

## Access and licensing

* Only openly licensed sources are enabled by default. Each dataset's licence, source URL and retrieval time are
  stored and shown in the Data Observatory.
* **Credential-gated sources (IPC API, ACLED API, NASA Earthdata) are optional connectors.** They stay disabled
  without credentials, record `credentials_required`, and are never bypassed. Credentials come from environment variables only.
* Collection is polite: a generic User-Agent without personal details, ≥ 1 s between requests per host, bounded
  retries with back-off, and re-download only when the dataset's update policy has elapsed.

## Appropriate use

THARA is a research and analysis tool. It can help analysts ask where to look and how certain the evidence is. It
must not be the sole basis for targeting or withholding assistance, and it does not replace IPC analyses, FEWS NET
outlooks or field assessments.
