# Model H — Scenario simulation (hypothetical)

`backend/thara/models/scenarios.py` · API `POST /api/v1/scenarios/simulate` · page *Scenario Simulator*

## Method

1. Take the forecast frame (latest features per locality) and apply user shocks to the drivers: price %, rainfall %,
   NDVI %, displacement %, conflict %.
2. Push the baseline and the shocked frame through **Model B's posterior predictive** with common random numbers
   (seed 4242, 4,000 draws). The difference therefore reflects the shock, not Monte Carlo noise.
3. Report the additional people in Phase 3+ (median and 90% interval) per locality and nationally. Each shock is shown
   with the coefficient and credible interval that carries it.
4. **Assistance** (coverage % × effect %) is an *assumption*, not an estimated relationship. It is applied after the
   model and reported in a separate field (`assumption_based_adjustments`).

Localities without a baseline population get no people count. They are listed in
`localities_excluded_no_population` and are never counted as zero. Each run is stored in `scenario_definitions` and `audit_log`.

## Example

Prices +50% and rainfall −30%, all localities: **+0.74M people in Phase 3+ (90% interval −0.12M to +1.63M)**.
v1.0 of Model B gave +1.11M (0.31M – 1.90M). With spatially structured shocks in Model B v1.1, the rainfall
effect is no longer distinguishable from zero. The price coefficient turned slightly positive but its interval still
includes zero, so the scenario's interval now includes **no effect**. This is the honest consequence of
propagating only relationships the data supports. The UI shows the coefficient table next to every result so the user
can see this.

The engine loads the fitted Model B posterior saved by the pipeline, so a simulation takes about one second and
uses exactly the model behind the published estimates. Because Model B v1.1 draws a spatially correlated field for
the forecast round, national baseline totals have realistic, wider uncertainty. Shock *differences* use common
random numbers, so that field cancels in the difference.

## Limitations

* The scenario only propagates what Model B learned from six IPC rounds. Mechanisms absent from the data, such as
  sieges, market closure or aid blockades, cannot appear.
* Shocks are applied uniformly to the selected localities and are independent of each other.
* Results are `hypothetical_scenario`. They are not forecasts and not statements about events.
