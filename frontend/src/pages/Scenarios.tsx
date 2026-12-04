import { useState } from 'react'
import { Card, DataTable, ErrorBox, NatureBadge, Notice } from '../components/ui'
import { postJSON, useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtDate, fmtInt, fmtNum, fmtPct, fmtPeople, fmtProb } from '../lib/format'

interface Shock { key: string; label: string; min: number; max: number; step: number; hint: string }
const SHOCKS: Shock[] = [
  { key: 'price_change_pct', label: 'Staple price level', min: -50, max: 200, step: 5, hint: 'Shifts year-on-year sorghum price change' },
  { key: 'rainfall_change_pct', label: 'Seasonal rainfall', min: -80, max: 80, step: 5, hint: 'Scales seasonal rainfall % of normal' },
  { key: 'ndvi_change_pct', label: 'Vegetation (NDVI)', min: -50, max: 50, step: 5, hint: 'Scales seasonal NDVI % of normal' },
  { key: 'displacement_change_pct', label: 'Displacement (IDPs)', min: -50, max: 300, step: 10, hint: 'Scales IDP share in every locality' },
  { key: 'conflict_change_pct', label: 'Conflict intensity', min: -80, max: 300, step: 10, hint: 'Scales conflict event rates' },
]
const PRESETS: Record<string, Record<string, number>> = {
  'Poor rains + price spike': { rainfall_change_pct: -30, price_change_pct: 50 },
  'Conflict escalation': { conflict_change_pct: 100, displacement_change_pct: 50 },
  'De-escalation': { conflict_change_pct: -50 },
}

export default function Scenarios() {
  const [s, setS] = useState<Record<string, number>>({})
  const [assist, setAssist] = useState({ on: false, cov: 30, eff: 50 })
  const [name, setName] = useState('custom scenario')
  const [res, setRes] = useState<J | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const recent = useApi<J[]>(res ? `/api/v1/scenarios?r=${res.scenario_id}` : '/api/v1/scenarios')

  const run = async () => {
    setBusy(true); setErr(null)
    try {
      const body: J = { name, ...s }
      if (assist.on) { body.assistance_coverage_pct = assist.cov; body.assistance_effect_pct = assist.eff }
      setRes(await postJSON('/api/v1/scenarios/simulate', body))
    } catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }
  const tot = res?.national_additional_people_phase3plus
  return (
    <div>
      <div className="page-head">
        <h1>Scenario simulator</h1>
        <p>Explore how hypothetical shocks would change the Model B estimates through the relationships it actually estimated,
          with full posterior uncertainty. Baseline and scenario share the same random draws, so differences isolate the shock.</p>
      </div>
      <Notice kind="warn"><b>Hypothetical scenarios are not forecasts.</b> A shock only matters as much as the data say it does: where
        Model B’s estimated effect is weak or uncertain, the simulated impact will be small and uncertain too. The simulator never
        adds effects that were not estimated.</Notice>
      <div className="grid" style={{ gridTemplateColumns: 'minmax(300px, 380px) minmax(0, 1fr)' }}>
        <Card title="Shocks" right={<NatureBadge nature="hypothetical_scenario" />}>
          <div className="field"><label>Name</label><input type="text" value={name} onChange={(e) => setName(e.target.value)} /></div>
          <div className="pill-list" style={{ marginBottom: 12 }}>
            {Object.entries(PRESETS).map(([k, v]) => <button key={k} className="small" onClick={() => { setS(v); setName(k) }}>{k}</button>)}
            <button className="small" onClick={() => { setS({}); setName('custom scenario') }}>Reset</button>
          </div>
          {SHOCKS.map((sh) => (
            <div className="field" key={sh.key}>
              <label htmlFor={sh.key}>{sh.label}<b>{(s[sh.key] ?? 0) > 0 ? '+' : ''}{s[sh.key] ?? 0}%</b></label>
              <input id={sh.key} type="range" min={sh.min} max={sh.max} step={sh.step} value={s[sh.key] ?? 0}
                onChange={(e) => setS({ ...s, [sh.key]: Number(e.target.value) })} />
              <span className="hint">{sh.hint}</span>
            </div>
          ))}
          <fieldset style={{ border: '1px dashed var(--border)', borderRadius: 8, padding: 10 }}>
            <legend className="small"><label><input type="checkbox" checked={assist.on} onChange={(e) => setAssist({ ...assist, on: e.target.checked })} /> Assistance assumption</label></legend>
            <p className="small muted">THARA has no data on assistance effects. This is a pure user assumption, applied after the model and reported separately.</p>
            <div className="field"><label>Coverage of Phase 3+ population<b>{assist.cov}%</b></label>
              <input type="range" min={0} max={100} step={5} value={assist.cov} disabled={!assist.on} onChange={(e) => setAssist({ ...assist, cov: Number(e.target.value) })} /></div>
            <div className="field"><label>Share of reached people moved out of Phase 3+<b>{assist.eff}%</b></label>
              <input type="range" min={0} max={100} step={5} value={assist.eff} disabled={!assist.on} onChange={(e) => setAssist({ ...assist, eff: Number(e.target.value) })} /></div>
          </fieldset>
          <button className="primary" style={{ marginTop: 12, width: '100%' }} onClick={run} disabled={busy}>{busy ? 'Simulating… (first run fits the model, ~30 s)' : 'Run simulation'}</button>
        </Card>
        <div className="grid" style={{ gap: 12, alignContent: 'start' }}>
          {err && <ErrorBox error={err} />}
          {!res && !err && <Card><p className="muted">Set shocks and run a simulation. Results show the change relative to the model baseline
            for the target period, with 90% intervals.</p></Card>}
          {res && (
            <>
              <div className="grid g3">
                <div className="card stat"><div className="label">Additional people in Phase 3+ (median)</div>
                  <div className="value">{(tot.median >= 0 ? '+' : '') + fmtPeople(tot.median)}</div>
                  <div className="note">90% interval {fmtPeople(tot.q05)} to {fmtPeople(tot.q95)}
                    {tot.localities_excluded_no_population?.length > 0 &&
                      <> · excludes {tot.localities_excluded_no_population.length} {tot.localities_excluded_no_population.length === 1 ? 'locality' : 'localities'} without population data</>}</div></div>
                <div className="card stat"><div className="label">Target period</div><div className="value" style={{ fontSize: 20 }}>{fmtDate(res.target_period_start)}</div>
                  <div className="note">issued {fmtDate(res.issue_month)} · {res.n_localities} localities · {res.n_draws} draws</div></div>
                <div className="card stat"><div className="label">Interval crosses zero?</div><div className="value" style={{ fontSize: 20 }}>{tot.q05 < 0 && tot.q95 > 0 ? 'Yes' : 'No'}</div>
                  <div className="note">{tot.q05 < 0 && tot.q95 > 0 ? 'Direction of the national effect is uncertain.' : 'Direction is consistent across draws.'}</div></div>
              </div>
              <Card title="Estimated relationships used" sub="Model B posterior (standardised covariates)">
                <table className="data">
                  <thead><tr><th>Covariate</th><th>Shock</th><th className="num">Effect (mean)</th><th className="num">90% CI</th><th>Distinguishable from zero?</th></tr></thead>
                  <tbody>{res.estimated_relationships.map((r: J) => (
                    <tr key={r.term}><td>{r.term}</td><td>{r.shock}: {res.shocks[r.shock] ?? 0}%</td><td className="num">{fmtNum(r.coef_mean, 3)}</td>
                      <td className="num">{fmtNum(r.ci90[0], 3)} … {fmtNum(r.ci90[1], 3)}</td><td>{r.ci90[0] < 0 && r.ci90[1] > 0 ? 'no' : 'yes'}</td></tr>))}</tbody>
                </table>
                {res.assumption_based_adjustments && <Notice kind="warn">Assumption-based adjustment applied: {res.assumption_based_adjustments.assistance_coverage_pct}% coverage ×
                  {' '}{res.assumption_based_adjustments.assistance_effect_pct}% effect. {res.assumption_based_adjustments.note}</Notice>}
              </Card>
              <Card title="Localities most affected" sub="median change in Phase 3+ share">
                <DataTable rows={res.localities} maxHeight={380} initialSort={{ key: 'difference_median', dir: -1 }} search={(r) => r.name} cols={[
                  { key: 'name', label: 'Locality' },
                  { key: 'baseline_share_median', label: 'Baseline', num: true, render: (r: J) => fmtPct(r.baseline_share_median, 0) },
                  { key: 'scenario_share_median', label: 'Scenario', num: true, render: (r: J) => fmtPct(r.scenario_share_median, 0) },
                  { key: 'difference_median', label: 'Change', num: true, render: (r: J) => `${fmtPct(r.difference_median, 1)} (${fmtPct(r.difference_q05, 1)}…${fmtPct(r.difference_q95, 1)})` },
                  { key: 'p_scenario_ge_20pct', label: 'P(≥20%) base → scen.', num: true, render: (r: J) => `${fmtProb(r.p_baseline_ge_20pct)} → ${fmtProb(r.p_scenario_ge_20pct)}` },
                  { key: 'additional_people_phase3plus_median', label: 'Δ people', num: true, render: (r: J) => fmtInt(r.additional_people_phase3plus_median) },
                ]} />
                <p className="small muted">{res.warning}</p>
              </Card>
            </>
          )}
          <Card title="Recent scenarios" sub="audit trail">
            <DataTable rows={recent.data ?? []} loading={recent.loading} maxHeight={220} cols={[
              { key: 'created_at', label: 'When', render: (r: J) => fmtDate(r.created_at) }, { key: 'name', label: 'Name' },
              { key: 'shocks', label: 'Shocks', render: (r: J) => <code>{JSON.stringify(Object.fromEntries(Object.entries(r.shocks ?? {}).filter(([k, v]) => k.endsWith('_pct') && v)))}</code> },
            ]} />
          </Card>
        </div>
      </div>
    </div>
  )
}
