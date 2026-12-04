# Model E — Staple food prices

`backend/thara/models/prices.py`

## Data

WFP market prices (HDX), retail, in SDG. Each commodity gets a national monthly **median across reporting markets**.
Markets enter and leave the panel (see *Selection bias* below), so a **composition-adjusted index** is computed alongside it. Series: sorghum (121 months), millet (121),
wheat flour (76). A series needs ≥ 48 observations to be modelled.

## Indicators

Year-on-year and month-on-month change, and an anomaly z-score. The anomaly is the log-price deviation from its
trailing 12-month mean, standardised by the previous 36 months of deviations. Also the year-on-year change in
USD (WFP USD prices) and the cost of a 13.5 kg cereal ration in SDG and USD. All are labelled `derived`.

## Forecast models (log prices)

`naive` (random walk), `seasonal_naive`, `ets_damped` (additive damped trend), and `sarima (1,1,1)(0,1,1)12`.

Backtest: rolling origins, horizons 1–6 months. Models are scored and selected on the last 24 origins, as in
v1.0. A model replaces the naive random walk only if its pooled RMSE (log) is lower. (v1.1 runs 48 origins; the 24
earlier ones supply errors for interval calibration.)

| Commodity | naive | seasonal naive | damped ETS | SARIMA | Chosen |
|---|---|---|---|---|---|
| Sorghum | **0.363** | 0.810 | 0.444 | 0.383 | naive |
| Millet | 0.296 | 0.704 | 0.347 | **0.286** | SARIMA (−3.5%) |
| Wheat flour | **0.217** | 0.493 | 0.221 | 0.246 | naive |

## Prediction intervals (v1.1: conformal)

The models' own 80% intervals were too narrow. They assume constant volatility, and Sudan's volatility jumps.
v1.1 adds **conformal intervals**: for horizon *h*, the 10th–90th empirical quantiles (with the finite-sample
correction) of the model's last ≤ 36 out-of-sample errors at that horizon, used once ≥ 8 exist. They are evaluated
**sequentially**: the interval at origin *o* uses only errors whose target month was already observed at *o*.

| Commodity (chosen model) | Model interval coverage | Conformal coverage | Mean width, model → conformal (log) |
|---|---|---|---|
| Sorghum (naive) | 0.65 | **0.81** | 0.49 → 0.92 |
| Millet (SARIMA) | 0.71 | **0.89** | 0.57 → 0.86 |
| Wheat flour (naive) | 0.87 | **0.82** | 0.58 → 0.66 |

Same backtest rows, nominal 80%. The live forecast uses conformal intervals when they were closer to 80% than the
model's own on these rows (true for all three; `interval_method` in `art_model_e_forecasts`). The honest
intervals are wide: for sorghum, the 80% range spans roughly a factor of 2.5 between lower and upper bound. The
choice of method was made on the same rows it is reported on.

## Selection bias (v1.1)

There is one market per state (two in North Darfur), and coverage is far from stable:

* **Reporting gaps.** Since 2021 there were 37 gaps for sorghum in 15 of 19 markets, and 5 markets are currently silent:
  * Al Fashir since November 2025;
  * Nyala since June 2026;
  * El Fula, Ed Damer and El Gedarif.
* **Composition change.** Six markets joined in 2023–24 (Wad Medani, El Gedarif, Khartoum, Ed Damer, Dongola, Singa).

Two tests (`selection_bias_analysis`, stored in `art_model_e_reporting_gaps` and `art_model_e_selection_bias`):

| | Sorghum | Millet | Wheat flour |
|---|---|---|---|
| Local conflict rate during a gap vs. the same market's reporting months (geometric mean ratio, 95% bootstrap CI) | **+27%** (+5% to +56%) | **+21%** (+1% to +49%) | +9% (−10% to +33%) |
| Price change across a closed gap in excess of the adjusted index (re-entry jump) | +4% (−9% to +19%) | +6% (−5% to +20%) | −4% (−19% to +10%) |

Markets go silent when local conflict is higher, so the national series over-represents calmer periods and places.
Whether this biases prices is **not established**: the re-entry jumps are positive for sorghum and millet but
indistinguishable from zero.

**Composition-adjusted index.** A time-dummy regression with market fixed effects,
log p<sub>m,t</sub> = α<sub>m</sub> + δ<sub>t</sub>, estimated from 2019. δ<sub>t</sub> compares each market only
with itself, so entry and exit cannot move it, and it has no chain drift. Months without any report get no value.
It differs materially from the median:

* the median was up to 35% below the adjusted level (sorghum, September 2025; millet 28%, wheat flour 42% in August–September 2025);
* latest year-on-year change, sorghum: median **+322%**, adjusted **+156%**;
* latest year-on-year change, millet: median **+252%**, adjusted **+152%**.

Both series are shown on the Markets page. Neither is the "true" national price, and both cover only reporting
markets. Forecasts still model the median, for comparability with the v1.0 backtest.

**Findings.** During hyperinflation and war, a random walk is hard to beat. SARIMA is only marginally better, and only
for millet. Calibrated intervals are wide.

**Limitations.** National series hide large market differences. Gap analysis uses the ACLED-based conflict rate
of the market's locality, which itself reflects reporting intensity. Forecasts are not adjusted for exchange-rate
regime changes.
