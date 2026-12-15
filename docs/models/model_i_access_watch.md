# Model I: health and humanitarian access watch

`backend/thara/models/analytics.py::model_i_access_watch`

Model I covers THARA's questions 4 and 5: *where is healthcare accessibility deteriorating?* and *which communities
risk becoming inaccessible to humanitarian assistance?* It is a **count of warning signals**, not a forecast.
No public series measures health or humanitarian access directly, so there is nothing to train a forecast on or
validate one against. Every signal is shown with its value and the month it refers to.

| Signal | Source | Raised when | Level |
|---|---|---|---|
| Organisations reporting falling | OCHA 3W | last-3-month mean ≤ 70% of the previous 6-month mean (log1p ratio) | locality |
| No health organisation | OCHA 3W | no organisation reported health activities in any of the last 3 months | locality |
| Attacks on health care rising | Insecurity Insight | ≥ 3 reported in 6 months **and** more than in the 6 months before | state |
| Aid workers attacked | Insecurity Insight | ≥ 2 reported incidents in 6 months | state |
| Far from a hospital | HeiGIT | under 25% of people within a 1-hour drive of a hospital | locality (static) |

**Levels.**
* **high**: 3 or more signals raised.
* **watch**: 2 signals.
* **low**: 0–1 signals.
* **insufficient evidence**: fewer than 3 of the 5 signals observed.

The thresholds are round numbers fixed before the data were examined. They were not tuned.

**Check against IPC.** As a sanity check, the flag count is recomputed at each IPC issue month using only data
available then, and correlated with the following change in the Phase 3+ share. Rounds before 2024 have no 3W
signals, so they are scored on the state attack counts and hospital access alone. The hospital measure is a single
2026 snapshot of the pre-war network, applied to every round.

Result (2026-12-15): **Spearman ρ = 0.053, p = 0.15, n = 733 locality-rounds, 5 rounds.** There is no detectable
association with later food-security change. That is expected: the signals describe access, not food security, and
they are not used to forecast IPC. The current result is stored in `model_versions.validation_strategy` and shown on
the page.

**Current output (data to 2026-11).**
* Levels: 6 localities high, 45 watch, 138 low.
* Signals raised: far from a hospital in 93 localities, aid workers attacked in the state in 58, attacks on health
  care rising in 29, organisations reporting falling in 7, no health organisation in 6.
* The hospital signal is structural and raises the count wherever it applies. Read the individual signals, not just the level.

**Limitations.**
* The 3W counts organisations that *reported*. A fall can mean withdrawal, lost access or late reporting, and
  recent months are often revised upward.
* Attack counts are reported incidents per state, so they are under-counted where reporting itself is cut off, and
  the same value applies to every locality in a state.
* Hospital access is *potential* access to facilities mapped in OpenStreetMap before the war. It cannot say which
  hospitals still function.
* THARA stores no facility locations, routes, convoy or movement data (see [ETHICS](../ETHICS.md)), so it cannot say
  where access is blocked, only where the warning signs accumulate.

## Health domain in Model A

Model A also tests the state-level attack counts (`health_attacks_6m`, `aid_incidents_6m`, log1p) as an extra domain
in two candidates, `ridge_logit_plus_health` and `lightgbm_plus_health`, under the usual selection rule.
Result: neither beats persistence, so persistence stays primary. Mean MAE over the rolling-origin folds:
LightGBM 0.113 → 0.112 with health, ridge-logit 0.132 → 0.129, persistence 0.086. The gain is too small to matter. Partner
counts are not used in Model A because they start in 2024 and would cover only the last test rounds.
