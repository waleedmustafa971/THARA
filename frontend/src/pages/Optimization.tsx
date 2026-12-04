import { useCallback, useState } from 'react'
import { base, Chart, line, valueAxis } from '../components/Chart'
import { Card, DataTable, ErrorBox, NatureBadge, Notice, Segmented } from '../components/ui'
import { postJSON } from '../lib/api'
import type { J } from '../lib/api'
import { fmtInt, fmtNum, fmtPct, fmtPeople } from '../lib/format'
import { analysisLabel, tr, tx, useLang } from '../lib/i18n'
import { useNames } from '../lib/names'
import type { Tokens } from '../lib/theme'

interface Hub { name: string; lon: number; lat: number }

export default function Optimization() {
  const { t } = useLang()
  const { place, stateName } = useNames()
  const [budget, setBudget] = useState(50)
  const [ration, setRation] = useState(25)
  const [transport, setTransport] = useState(1.5)
  const [access, setAccess] = useState(100)
  const [floor, setFloor] = useState(0)
  const [objective, setObjective] = useState<'efficiency' | 'equity'>('efficiency')
  const [need, setNeed] = useState<'ipc_latest_current' | 'ipc_latest_projection'>('ipc_latest_current')
  const [w, setW] = useState({ phase3: 1, phase4: 2, phase5: 4 })
  const [hubs, setHubs] = useState<Hub[]>(() => [{ name: tr('Port Sudan (hypothetical hub)'), lon: 37.22, lat: 19.62 }])
  const [res, setRes] = useState<J | null>(null)
  const [err, setErr] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const run = async () => {
    setBusy(true); setErr(null)
    try {
      setRes(await postJSON('/api/v1/optimization/run', {
        budget_usd: budget * 1e6, ration_cost_usd_per_person: ration, transport_cost_usd_per_person_per_100km: transport,
        default_accessible_fraction: access / 100, min_coverage_floor: floor / 100, objective, need_source: need,
        severity_weights: w, hubs,
      }))
    } catch (e) { setErr((e as Error).message) } finally { setBusy(false) }
  }
  const sens: J[] = res ? [...res.budget_sensitivity, { budget_factor: 1, people_assisted: res.people_assisted }].sort((a, b) => a.budget_factor - b.budget_factor) : []
  const sensOpt = useCallback((t: Tokens) => base(t, {
    xAxis: valueAxis(t, { name: tr('budget (USD millions)'), nameLocation: 'middle', nameGap: 24, splitLine: { show: false }, min: 'dataMin', max: 'dataMax' }),
    yAxis: valueAxis(t, { axisLabel: { color: t.ink2, formatter: (v: number) => fmtPeople(v) } }),
    legend: { show: false }, tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => fmtInt(v) },
    series: [line(tr('People assisted'), sens.map((s) => [s.budget_factor * budget, s.people_assisted]), t.series[0], { showSymbol: true })],
  }), [sens, budget])

  const num = (v: number, set: (n: number) => void, label: string, hint: string, step = 1) => (
    <div className="field"><label>{t(label)}</label><input type="number" value={v} step={step} min={0} onChange={(e) => set(Number(e.target.value))} /><span className="hint">{t(hint)}</span></div>
  )
  return (
    <div>
      <div className="page-head">
        <h1>{t('Aid allocation optimisation')}</h1>
        <p>{t('A transparent linear-programming exercise (HiGHS solver) that allocates a hypothetical budget of monthly rations across localities, using official IPC Phase 3+ populations as the need. Every input is a visible assumption.')}</p>
      </div>
      <Notice kind="crit"><b>{t('Hypothetical decision-support only.')}</b> {t('THARA has no data on real stocks, pipelines, costs, routes, warehouses or humanitarian access, and does not use or display any. The default hub, costs and budget are illustrative. Results show how allocations respond to assumptions, not what any organisation should do.')}</Notice>
      <div className="grid" style={{ gridTemplateColumns: 'minmax(300px, 380px) minmax(0, 1fr)' }}>
        <Card title={t('Assumptions')} right={<NatureBadge nature="hypothetical_scenario" />}>
          {num(budget, setBudget, 'Budget (USD millions)', 'Total available for one month')}
          {num(ration, setRation, 'Ration cost (USD/person/month)', 'Illustrative food basket cost', 0.5)}
          {num(transport, setTransport, 'Transport (USD/person per 100 km)', 'Straight-line distance from nearest hub', 0.1)}
          <div className="field"><label>{t('Accessible fraction of need')}<b>{access}%</b></label>
            <input type="range" min={0} max={100} step={5} value={access} onChange={(e) => setAccess(Number(e.target.value))} />
            <span className="hint">{t('Upper bound on people reachable in every locality (uniform assumption)')}</span></div>
          <div className="field"><label>{t('Minimum coverage floor')}<b>{floor}%</b></label>
            <input type="range" min={0} max={50} step={1} value={floor} onChange={(e) => setFloor(Number(e.target.value))} />
            <span className="hint">{t('Dropped (and reported) if infeasible under the budget')}</span></div>
          <div className="field"><label>{t('Objective')}</label>
            <Segmented label={t('Objective')} value={objective} onChange={setObjective} options={[{ value: 'efficiency', label: t('Severity-weighted reach') }, { value: 'equity', label: t('Max–min coverage') }]} /></div>
          <div className="field"><label>{t('Need basis')}</label>
            <Segmented label={t('Need source')} value={need} onChange={setNeed} options={[{ value: 'ipc_latest_current', label: t('IPC current') }, { value: 'ipc_latest_projection', label: t('IPC projection') }]} /></div>
          <div className="field"><label>{t('Severity weights (Phase 3 / 4 / 5)')}</label>
            <div style={{ display: 'flex', gap: 6 }}>
              {(['phase3', 'phase4', 'phase5'] as const).map((k, i) => <input key={k} type="number" min={0} step={0.5} value={w[k]} aria-label={t('weight, Phase {p}', { p: i + 3 })} style={{ width: 70 }} onChange={(e) => setW({ ...w, [k]: Number(e.target.value) })} />)}
            </div></div>
          <div className="field"><label>{t('Hypothetical hubs')}</label>
            {hubs.map((h, i) => (
              <div key={i} style={{ display: 'flex', gap: 4, marginBottom: 4 }}>
                <input type="text" value={h.name} aria-label={t('hub name')} style={{ flex: 1, minWidth: 0 }} onChange={(e) => setHubs(hubs.map((x, j) => j === i ? { ...x, name: e.target.value } : x))} />
                <input type="number" value={h.lon} step={0.1} aria-label={t('hub longitude')} style={{ width: 70 }} onChange={(e) => setHubs(hubs.map((x, j) => j === i ? { ...x, lon: Number(e.target.value) } : x))} />
                <input type="number" value={h.lat} step={0.1} aria-label={t('hub latitude')} style={{ width: 64 }} onChange={(e) => setHubs(hubs.map((x, j) => j === i ? { ...x, lat: Number(e.target.value) } : x))} />
                {hubs.length > 1 && <button aria-label={t('remove hub')} onClick={() => setHubs(hubs.filter((_, j) => j !== i))}>✕</button>}
              </div>
            ))}
            <button className="small" onClick={() => setHubs([...hubs, { name: t('Hub (hypothetical)'), lon: 32.5, lat: 15.6 }])}>{t('+ Add hub')}</button>
          </div>
          <button className="primary" style={{ width: '100%' }} onClick={run} disabled={busy}>{busy ? t('Solving…') : t('Solve')}</button>
        </Card>
        <div className="grid" style={{ gap: 12, alignContent: 'start' }}>
          {err && <ErrorBox error={err} />}
          {!res && !err && <Card><p className="muted">{t('Set assumptions and solve. The solver maximises severity-weighted people reached (or the minimum coverage across localities) subject to the budget and access bounds.')}</p></Card>}
          {res?.status === 'infeasible' && <ErrorBox error={t('Infeasible: {m}', { m: res.message })} />}
          {res?.status === 'optimal' && (
            <>
              <div className="grid g4">
                <div className="card stat"><div className="label">{t('People assisted')}</div><div className="value">{fmtPeople(res.people_assisted)}</div><div className="note">{t('of {n} in Phase 3+ ({p})', { n: fmtPeople(res.total_need_people), p: fmtPct(res.people_assisted / res.total_need_people, 1) })}</div></div>
                <div className="card stat"><div className="label">{t('Budget used')}</div><div className="value">{t('${v}M', { v: fmtNum(res.budget_used_usd / 1e6, 1) })}</div><div className="note">{t('objective: {o}', { o: tx(res.objective) })}</div></div>
                <div className="card stat"><div className="label">{res.objective === 'equity' ? t('Minimum coverage achieved') : t('Marginal benefit')}</div>
                  <div className="value">{res.objective === 'equity' ? fmtPct(res.equity_min_coverage, 1) : fmtNum(res.budget_shadow_price_benefit_per_usd * 1e6, 0)}</div>
                  <div className="note">{res.objective === 'equity' ? t('of accessible need, in every locality') : t('weighted people per extra US$1M (budget dual)')}</div></div>
                <div className="card stat"><div className="label">{t('Localities receiving aid')}</div><div className="value">{res.allocations.filter((a: J) => a.allocated_people > 0.5).length}</div><div className="note">{t('of {n} with Phase 3+ need', { n: res.allocations.length })}</div></div>
              </div>
              {res.notes && <Notice kind="warn">{tx(res.notes)}</Notice>}
              <Card title={t('Budget sensitivity')} sub={t('people assisted at ±10% and ±20% budget')}>
                <Chart option={sensOpt} className="chart short" ariaLabel={t('Budget sensitivity')}
                  table={{ columns: [t('Budget factor'), t('People assisted')], rows: sens.map((s) => [s.budget_factor, fmtInt(s.people_assisted)]) }} />
                <p className="small muted">{t('An efficiency objective concentrates aid where cost per weighted person is lowest (often closest to hubs). Compare with the max–min objective to see the equity–efficiency trade-off.')}</p>
              </Card>
              <Card title={t('Allocation by locality')} sub={String(res.need_basis).replace(/^IPC Phase 3\+ population, (\S+) \(analyses: (.*)\)$/, (_m: string, a: string, b: string) => t('IPC Phase 3+ population, {src} (analyses: {an})', { src: t(a === 'ipc_latest_current' ? 'IPC current' : 'IPC projection'), an: analysisLabel(b) }))}>
                <DataTable rows={res.allocations} maxHeight={400} initialSort={{ key: 'allocated_people', dir: -1 }} search={(r) => `${r.name_en} ${r.adm1_name} ${place(r.geo_id, r.name_en)}`} cols={[
                  { key: 'name_en', label: t('Locality'), render: (r: J) => <span>{place(r.geo_id, r.name_en)} <span className="muted small">{stateName(r.adm1_name)}</span></span> },
                  { key: 'need', label: t('Need (Phase 3+)'), num: true, render: (r: J) => fmtInt(r.need) },
                  { key: 'weight', label: t('Severity wt'), num: true, render: (r: J) => fmtNum(r.weight, 2) },
                  { key: 'distance_km_to_hub', label: t('km to hub'), num: true, render: (r: J) => fmtInt(r.distance_km_to_hub) },
                  { key: 'cost_per_person', label: t('USD/person'), num: true, render: (r: J) => fmtNum(r.cost_per_person, 2) },
                  { key: 'allocated_people', label: t('Allocated'), num: true, render: (r: J) => fmtInt(r.allocated_people) },
                  { key: 'coverage_of_need', label: t('Coverage'), num: true, render: (r: J) => fmtPct(r.coverage_of_need, 0) },
                ]} />
              </Card>
              <Card title={t('Assumptions used (returned by the solver)')}>
                <pre className="small" style={{ whiteSpace: 'pre-wrap', margin: 0 }}>{JSON.stringify(res.assumptions, null, 2)}</pre>
                <p className="small muted">{tx(res.warning)}</p>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
