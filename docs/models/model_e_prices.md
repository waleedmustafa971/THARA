# Model E — Staple food prices

`backend/thara/models/prices.py`

## Data

WFP market prices (HDX), retail, in SDG. Each commodity gets a national monthly **median across reporting markets**.
Markets enter and leave the panel, and the median is robust to that. Series: sorghum (121 months), millet (121),
wheat flour (76). A series needs ≥ 48 observations to be modelled.

## Indicators

Year-on-year and month-on-month change, and an anomaly z-score. The anomaly is the log-price deviation from its
trailing 12-month mean, standardised by the previous 36 months of deviations. Also the year-on-year change in
USD (WFP USD prices) and the cost of a 13.5 kg cereal ration in SDG and USD. All are labelled `derived`.

## Forecast models (log prices)

`naive` (random walk), `seasonal_naive`, `ets_damped` (additive damped trend), and `sarima (1,1,1)(0,1,1)12`.

Backtest: 24 rolling origins, horizons 1–6 months. A model replaces the naive random walk only if its pooled RMSE
(log) is lower.

| Commodity | naive | seasonal naive | damped ETS | SARIMA | Chosen | 80% PI coverage (chosen) |
|---|---|---|---|---|---|---|
| Sorghum | **0.363** | 0.810 | 0.444 | 0.383 | naive | 0.65 |
| Millet | 0.296 | 0.704 | 0.347 | **0.286** | SARIMA (−3.5%) | 0.71 |
| Wheat flour | **0.217** | 0.493 | 0.221 | 0.246 | naive | 0.86 |

**Findings.** During hyperinflation and war, a random walk is hard to beat. SARIMA is only marginally better, and only
for millet. Prediction intervals **under-cover** for sorghum and millet (nominal 80%), so treat them as too narrow.

**Limitations.** National medians hide large market differences. Besieged markets such as El Fasher stop
reporting, which biases the median toward accessible markets. Forecasts are not adjusted for exchange-rate regime changes.
