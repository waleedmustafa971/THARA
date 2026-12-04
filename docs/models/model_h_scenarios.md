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

Prices +50% and rainfall −30%, all localities: **+1.11M people in Phase 3+ (90% interval 0.31M – 1.90M)**.
Almost all of it comes from the rainfall term. The price coefficient is slightly negative and its interval includes zero
(see Model B), so **a price shock alone does not raise the estimate**. This is the honest consequence of only propagating
relationships the data supports. The UI shows the coefficient table next to every result so the user can see this.

## Limitations

* The scenario only propagates what Model B learned from six IPC rounds. Mechanisms absent from the data, such as
  sieges, market closure or aid blockades, cannot appear.
* Shocks are applied uniformly to the selected localities and are independent of each other.
* Results are `hypothetical_scenario`. They are not forecasts and not statements about events.
