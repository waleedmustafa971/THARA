import { Card, Notice } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtNum } from '../lib/format'

function Live({ model, metric, split = 'rolling_origin', d = 3 }: { model: string; metric: string; split?: string; d?: number }) {
  const e = useApi<J>(`/api/v1/models/${model}/evaluation`)
  const m = (e.data?.metrics ?? []).find((x: J) => x.metric === metric && x.split_strategy === split && x.segment === 'all')
  return <b>{m ? fmtNum(m.value, d) : '…'}</b>
}

export default function Methodology() {
  const cmp = useApi<J[]>('/api/v1/models/comparison/food-security')
  const ro = (cmp.data ?? []).filter((r: J) => r.split_strategy === 'rolling_origin')
  const mae = (m: string) => fmtNum(ro.find((r: J) => r.model === m)?.mae, 3)
  const bench = (cmp.data ?? []).find((r: J) => r.model === 'benchmark_ipc_projection')
  return (
    <div className="prose">
      <div className="page-head">
        <h1>Research &amp; methodology</h1>
        <p>How THARA collects, processes and models data, what its models can and cannot do, and the ethical rules it follows.
          Numbers on this page are read live from the model registry.</p>
      </div>
      <Notice kind="crit">THARA is a research and decision-support tool. It never presents model output as an official IPC
        classification and never declares famine. Official classifications come only from the IPC and its Famine Review Committee.</Notice>

      <Card title="1 · Data principles">
        <ul>
          <li><b>Real data, full provenance.</b> Every observation records its source, original URL, retrieval time, publication date,
            snapshot, processing version and a <i>data nature</i> label: observed, official assessment/projection, IPC-compatible
            (FEWS NET), satellite estimate, planning figure, derived, model estimate or hypothetical scenario.</li>
          <li><b>Three layers.</b> Raw (immutable, checksummed snapshots with manifests) → processed (unified observation schema,
            harmonised geography) → analytical (feature tables, model outputs).</li>
          <li><b>Missing is never zero.</b> Missing values keep a missingness status (<code>missing_in_source</code>,
            <code> not_analysed</code>, <code>partial_period</code>). For example, IPC projections that classified only part of the
            population publish zeros for unprojected areas; THARA stores these as <i>not analysed</i> and recomputes shares over the
            classified population.</li>
          <li><b>No silent imputation.</b> Models use explicit missingness indicators per domain; each estimate reports which input
            domains were available and an observation status.</li>
          <li><b>Credentials and restrictions respected.</b> Sources that need registration (IPC API, ACLED, NASA Earthdata) have optional
            connectors driven by environment variables; they never run without credentials and restrictions are never bypassed.</li>
        </ul>
      </Card>

      <Card title="2 · Geography">
        <p>OCHA COD-AB boundaries (country, 18 states plus Abyei PCA, 189 localities) with COD-PS 2025 population. Source place names are
          matched by p-code, then exact normalised alias within state, then fuzzy match within state, then curated aliases, then the
          HDX HAPI crosswalk; IPC areas that are not a single locality (IDP/refugee groups, urban sub-areas, multi-locality groups) are
          kept as their own units with a component crosswalk. WFP markets are placed by point-in-polygon. Every match records its method.</p>
      </Card>

      <Card title="3 · Models">
        <h3>A · IPC outcome forecasting (3-month lead)</h3>
        <p>Targets are official IPC current-analysis shares per locality. Features are lagged so that only information available at
          the issue month is used, with publication lags applied identically in training and forecasting. Candidates: persistence,
          state climatology, ridge logit (IPC-only, no-spatial, full), LightGBM; classifiers for Phase 3+ area status; an ordinal logit
          for the derived phase. Rolling-origin MAE: persistence <b>{mae('baseline_persistence')}</b>, ridge IPC-only {mae('ridge_logit_ipc_only')},
          LightGBM {mae('lightgbm_full')}, ridge full {mae('ridge_logit_full')}. <b>No covariate model beats persistence</b>, so persistence is
          the primary point forecast. The official IPC projection achieved MAE {fmtNum(bench?.mae, 3)} (n={bench?.n}) where available,
          better than any THARA model.</p>
        <h3>B · Bayesian hierarchical early warning</h3>
        <p>Logit-normal model of the Phase 3+ (and 4+) share with a persistence offset, locality effects nested in states, round shocks
          with an uncertain mean drift, a spatially structured (ICAR) shock for each round, and level-free covariates (spatial gradient,
          environment, conflict, displacement, markets). A forecast draws a new spatial field, so neighbouring localities’ errors are
          correlated and state or national totals carry honest uncertainty. Fitted by an exact Gibbs sampler (4 chains; split R-hat,
          Geweke z and effective sample size). Out-of-sample point MAE
          <Live model="model_b_bayes_phase3plus" metric="mae" /> is worse than persistence, but threshold probabilities are informative:
          Brier <Live model="model_b_bayes_phase3plus" metric="thr_brier" />, false-negative rate
          <Live model="model_b_bayes_phase3plus" metric="thr_false_negative_rate" />. It is used for <i>probabilities of crossing the
          20% threshold</i>, with prior-sensitivity analysis and explicit missing-evidence diagnostics.</p>
        <h3>C · Spatial dependence</h3>
        <p>Moran’s I (rook adjacency, permutation inference) of Phase 3+ share, of round-to-round change and of out-of-sample residuals.
          Local Moran’s I (LISA) maps where localities resemble their neighbours, with false-discovery-rate correction because 189 tests
          are run at once. Adjacency is not assumed to imply similarity; it is tested every round.</p>
        <h3>D · Environmental stress</h3>
        <p>Rainfall and NDVI deficits standardised against each locality’s own 2015–2022 distribution for the same calendar month,
          plus drought persistence; lag correlations with subsequent IPC change carry bootstrap confidence intervals. They are weak.</p>
        <h3>E · Food prices</h3>
        <p>National median retail prices, shown with a composition-adjusted index (market fixed effects) because markets join and leave
          the sample; naive, seasonal naive, damped ETS and SARIMA on log prices, compared by rolling-origin backtests at horizons 1–6;
          a model is used only if it beats the naive random walk. Intervals are conformal (empirical quantiles of past out-of-sample
          errors) when that was better calibrated in a sequential backtest. Reporting gaps are tested against local conflict. Inflation, anomaly z-scores and a cereal
          ration cost proxy (explicitly not an affordability measure, as no income data exist).</p>
        <h3>F · Displacement pressure</h3>
        <p>Descriptive locality indicators from IOM DTM: IDP share of baseline population, growth, receiving-pressure class and a
          percentile-rank vulnerability composite.</p>
        <h3>G · Allocation optimisation</h3>
        <p>Linear programs (HiGHS) maximising severity-weighted reach or max–min coverage under a budget, with dual-based and
          budget-perturbation sensitivity. All operational inputs are user assumptions.</p>
        <h3>H · Scenario simulation</h3>
        <p>Monte Carlo over the Model B posterior with common random numbers; shocks propagate only through estimated relationships.
          Assistance effects are user assumptions, reported separately.</p>
      </Card>

      <Card title="4 · Validation">
        <p>Time-based rolling origin by IPC round (minimum two training rounds) is the selection criterion; leave-one-state-out spatial
          holdout is reported for transfer. Metrics: MAE, RMSE, bias, interval coverage and width, Brier score, log loss,
          precision/recall/F1, false-negative rate, ROC-AUC, PR-AUC, ranked probability score, calibration tables. Intervals use
          temporal split-conformal residuals (Model A) or the posterior predictive (Model B). A model worse than its baseline is never
          presented as an improvement. False negatives — missing a deterioration — are reported for every classifier.</p>
      </Card>

      <Card title="5 · Ethics &amp; safety">
        <ul>
          <li>No personal or household-level data are collected or stored. Displacement and conflict data are aggregated to locality-month.</li>
          <li>Event-level conflict coordinates (ACLED connector) are discarded on ingestion; no facility-level or convoy information is used or shown.</li>
          <li>Optimisation hubs and access are hypothetical inputs; THARA does not expose locations of humanitarian operations.</li>
          <li>Model outputs carry their uncertainty, data completeness and a “not an IPC classification” label everywhere they appear.</li>
          <li>Outbound requests use a generic research User-Agent, respect rate limits and never send user information.</li>
        </ul>
      </Card>

      <Card title="6 · Key limitations">
        <ul>
          <li>Only six IPC rounds since 2021 at locality level; temporal learning is very limited and the 2023 war is a structural break.</li>
          <li>Markets in conflict areas go silent during the worst periods (gaps coincide with higher local conflict), and there is only one
            market per state; many localities have no recent price data (state-level proxies are labelled).</li>
          <li>Baseline population predates massive displacement; per-capita rates are distorted in receiving and origin areas.</li>
          <li>Conflict data (ACLED via HAPI) reflect reporting intensity as well as events.</li>
          <li>No nutrition, mortality or household survey data: THARA cannot assess famine conditions.</li>
        </ul>
      </Card>
    </div>
  )
}
