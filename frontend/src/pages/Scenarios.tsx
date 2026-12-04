import { useState } from 'react'
import { Card, DataTable, ErrorBox, NatureBadge, Notice } from '../components/ui'
import { postJSON, useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtDate, fmtInt, fmtNum, fmtPct, fmtPeople, fmtProb } from '../lib/format'
import { L, tx, useLang } from '../lib/i18n'
import { useNames } from '../lib/names'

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
  const { t } = useLang()
  const { place } = useNames()
  const [s, setS] = useState<Record<string, number>>({})
  const [assist, setAssist] = useState({ on: false, cov: 30, eff: 50 })
  const [name, setName] = useState(() => t('custom scenario'))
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
  const crosses = tot && tot.q05 < 0 && tot.q95 > 0
  const nEx = tot?.localities_excluded_no_population?.length ?? 0
  return (
    <div>
      <div className="page-head">
        <h1>{t('Scenario simulator')}</h1>
        <p>{t('Explore how hypothetical shocks would change the Model B estimates through the relationships it actually estimated, with full posterior uncertainty. Baseline and scenario share the same random draws, so differences isolate the shock.')}</p>
      </div>
      <Notice kind="warn"><L en={<><b>Hypothetical scenarios are not forecasts.</b> A shock only matters as much as the data say it does: where
        Model B’s estimated effect is weak or uncertain, the simulated impact will be small and uncertain too. The simulator never
        adds effects that were not estimated.</>}
        ar={<><b>السيناريوهات الافتراضية ليست تنبؤات.</b> لا يكون للصدمة أثر إلا بقدر ما تُظهره البيانات: حيث يكون الأثر المقدَّر في
        النموذج B ضعيفًا أو غير مؤكد، يكون الأثر المحاكى صغيرًا وغير مؤكد كذلك. لا يضيف المحاكي أبدًا آثارًا لم تُقدَّر من البيانات.</>} /></Notice>
      <div className="grid" style={{ gridTemplateColumns: 'minmax(300px, 380px) minmax(0, 1fr)' }}>
        <Card title={t('Shocks')} right={<NatureBadge nature="hypothetical_scenario" />}>
          <div className="field"><label>{t('Name')}</label><input type="text" value={name} onChange={(e) => setName(e.target.value)} /></div>
          <div className="pill-list" style={{ marginBottom: 12 }}>
            {Object.entries(PRESETS).map(([k, v]) => <button key={k} className="small" onClick={() => { setS(v); setName(t(k)) }}>{t(k)}</button>)}
            <button className="small" onClick={() => { setS({}); setName(t('custom scenario')) }}>{t('Reset')}</button>
          </div>
          {SHOCKS.map((sh) => (
            <div className="field" key={sh.key}>
              <label htmlFor={sh.key}>{t(sh.label)}<b dir="ltr">{(s[sh.key] ?? 0) > 0 ? '+' : ''}{s[sh.key] ?? 0}%</b></label>
              <input id={sh.key} type="range" min={sh.min} max={sh.max} step={sh.step} value={s[sh.key] ?? 0}
                onChange={(e) => setS({ ...s, [sh.key]: Number(e.target.value) })} />
              <span className="hint">{t(sh.hint)}</span>
            </div>
          ))}
          <fieldset style={{ border: '1px dashed var(--border)', borderRadius: 8, padding: 10 }}>
            <legend className="small"><label><input type="checkbox" checked={assist.on} onChange={(e) => setAssist({ ...assist, on: e.target.checked })} /> {t('Assistance assumption')}</label></legend>
            <p className="small muted">{t('THARA has no data on assistance effects. This is a pure user assumption, applied after the model and reported separately.')}</p>
            <div className="field"><label>{t('Coverage of Phase 3+ population')}<b>{assist.cov}%</b></label>
              <input type="range" min={0} max={100} step={5} value={assist.cov} disabled={!assist.on} onChange={(e) => setAssist({ ...assist, cov: Number(e.target.value) })} /></div>
            <div className="field"><label>{t('Share of reached people moved out of Phase 3+')}<b>{assist.eff}%</b></label>
              <input type="range" min={0} max={100} step={5} value={assist.eff} disabled={!assist.on} onChange={(e) => setAssist({ ...assist, eff: Number(e.target.value) })} /></div>
          </fieldset>
          <button className="primary" style={{ marginTop: 12, width: '100%' }} onClick={run} disabled={busy}>{busy ? t('Simulating… (first run fits the model, ~30 s)') : t('Run simulation')}</button>
        </Card>
        <div className="grid" style={{ gap: 12, alignContent: 'start' }}>
          {err && <ErrorBox error={err} />}
          {!res && !err && <Card><p className="muted">{t('Set shocks and run a simulation. Results show the change relative to the model baseline for the target period, with 90% intervals.')}</p></Card>}
          {res && (
            <>
              <div className="grid g3">
                <div className="card stat"><div className="label">{t('Additional people in Phase 3+ (median)')}</div>
                  <div className="value">{(tot.median >= 0 ? '+' : '') + fmtPeople(tot.median)}</div>
                  <div className="note">{t('90% interval {lo} to {hi}', { lo: fmtPeople(tot.q05), hi: fmtPeople(tot.q95) })}
                    {nEx > 0 && <> · {t(nEx === 1 ? 'excludes {n} locality without population data' : 'excludes {n} localities without population data', { n: nEx })}</>}</div></div>
                <div className="card stat"><div className="label">{t('Target period')}</div><div className="value" style={{ fontSize: 20 }}>{fmtDate(res.target_period_start)}</div>
                  <div className="note">{t('issued {d} · {n} localities · {k} draws', { d: fmtDate(res.issue_month), n: res.n_localities, k: res.n_draws })}</div></div>
                <div className="card stat"><div className="label">{t('Interval crosses zero?')}</div><div className="value" style={{ fontSize: 20 }}>{crosses ? t('Yes') : t('No')}</div>
                  <div className="note">{crosses ? t('Direction of the national effect is uncertain.') : t('Direction is consistent across draws.')}</div></div>
              </div>
              <Card title={t('Estimated relationships used')} sub={t('Model B posterior (standardised covariates)')}>
                <table className="data">
                  <thead><tr><th>{t('Covariate')}</th><th>{t('Shock')}</th><th className="num">{t('Effect (mean)')}</th><th className="num">{t('90% CI')}</th><th>{t('Distinguishable from zero?')}</th></tr></thead>
                  <tbody>{res.estimated_relationships.map((r: J) => (
                    <tr key={r.term}><td>{tx(r.term)}</td><td>{tx(r.shock)}: <span dir="ltr">{res.shocks[r.shock] ?? 0}%</span></td><td className="num">{fmtNum(r.coef_mean, 3)}</td>
                      <td className="num">{fmtNum(r.ci90[0], 3)} … {fmtNum(r.ci90[1], 3)}</td><td>{r.ci90[0] < 0 && r.ci90[1] > 0 ? t('no') : t('yes')}</td></tr>))}</tbody>
                </table>
                {res.assumption_based_adjustments && <Notice kind="warn">{t('Assumption-based adjustment applied: {c}% coverage × {e}% effect.', { c: res.assumption_based_adjustments.assistance_coverage_pct, e: res.assumption_based_adjustments.assistance_effect_pct })} {tx(res.assumption_based_adjustments.note)}</Notice>}
              </Card>
              <Card title={t('Localities most affected')} sub={t('median change in Phase 3+ share')}>
                <DataTable rows={res.localities} maxHeight={380} initialSort={{ key: 'difference_median', dir: -1 }} search={(r) => `${r.name} ${place(r.geo_id, r.name)}`} cols={[
                  { key: 'name', label: t('Locality'), render: (r: J) => place(r.geo_id, r.name) },
                  { key: 'baseline_share_median', label: t('Baseline'), num: true, render: (r: J) => fmtPct(r.baseline_share_median, 0) },
                  { key: 'scenario_share_median', label: t('Scenario'), num: true, render: (r: J) => fmtPct(r.scenario_share_median, 0) },
                  { key: 'difference_median', label: t('Change'), num: true, render: (r: J) => `${fmtPct(r.difference_median, 1)} (${fmtPct(r.difference_q05, 1)}…${fmtPct(r.difference_q95, 1)})` },
                  { key: 'p_scenario_ge_20pct', label: t('P(≥20%) base → scen.'), num: true, render: (r: J) => `${fmtProb(r.p_baseline_ge_20pct)} → ${fmtProb(r.p_scenario_ge_20pct)}` },
                  { key: 'additional_people_phase3plus_median', label: t('Δ people'), num: true, render: (r: J) => fmtInt(r.additional_people_phase3plus_median) },
                ]} />
                <p className="small muted">{tx(res.warning)}</p>
              </Card>
            </>
          )}
          <Card title={t('Recent scenarios')} sub={t('audit trail')}>
            <DataTable rows={recent.data ?? []} loading={recent.loading} maxHeight={220} cols={[
              { key: 'created_at', label: t('When'), render: (r: J) => fmtDate(r.created_at) }, { key: 'name', label: t('Name'), render: (r: J) => tx(r.name) },
              { key: 'shocks', label: t('Shocks'), render: (r: J) => <code>{JSON.stringify(Object.fromEntries(Object.entries(r.shocks ?? {}).filter(([k, v]) => k.endsWith('_pct') && v)))}</code> },
            ]} />
          </Card>
        </div>
      </div>
    </div>
  )
}
