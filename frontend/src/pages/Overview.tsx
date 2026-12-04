import { useCallback } from 'react'
import { Link } from 'react-router-dom'
import { base, Chart, line, timeAxis, valueAxis } from '../components/Chart'
import { Card, DataTable, ErrorBox, Loading, MODEL_DISCLAIMER, NatureBadge, Notice, OBS_STATUS, ObsStatus, Stat } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { daysAgo, fmtDate, fmtInt, fmtNum, fmtPct, fmtPeople } from '../lib/format'
import type { Tokens } from '../lib/theme'

export default function Overview() {
  const o = useApi<J>('/api/v1/overview')
  const hist: J[] = o.data?.ipc_history_phase3plus ?? []
  const histOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { axisLabel: { color: t.ink2, formatter: (v: number) => fmtPeople(v) } }),
    tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => fmtInt(v) },
    legend: { show: false },
    series: [line('People in IPC Phase 3+ (current analyses)', hist.map((h) => [h.ps, h.value]), t.series[0], { showSymbol: true })],
  }), [hist])

  if (o.error) return <ErrorBox error={o.error} />
  if (!o.data) return <Loading what="overview" />
  const L = o.data.latest_ipc
  const cur = L.periods?.current ?? {}
  const projs = Object.entries(L.periods ?? {}).filter(([k]) => k !== 'current') as [string, J][]
  const fc = (o.data.model_forecast_summary ?? [])[0]
  const cov = o.data.coverage ?? {}
  const ds: J[] = o.data.data_freshness ?? []
  return (
    <div>
      <div className="page-head">
        <h1>Sudan food security overview</h1>
        <p>Latest official IPC figures, recent trends, model early-warning estimates and the state of the evidence base.
          Official classifications and THARA model estimates are always labelled separately.</p>
      </div>

      <div className="grid g4" style={{ marginBottom: 16 }}>
        <Stat label="People in IPC Phase 3+ (Crisis or worse)" badge={<NatureBadge nature={cur.data_nature} />}
          value={fmtPeople(cur.ipc_phase3plus_population)}
          note={<>{fmtPct(cur.ipc_phase3plus_share, 0)} of {fmtPeople(cur.ipc_population_analyzed)} analysed · {cur.period} · IPC {L.analysis}</>} />
        <Stat label="People in IPC Phase 4 (Emergency)" value={fmtPeople(cur.ipc_phase4_population)} note={`Current period ${cur.period}`} />
        <Stat label="People in IPC Phase 5 (Catastrophe, household level)" value={fmtInt(cur.ipc_phase5_population)}
          note="Household Phase 5 is distinct from an area Famine classification." />
        <Stat label="Localities with adequate current data" value={`${cov.well_observed ?? 0} / 189`}
          note={<>{Object.entries(cov).filter(([k]) => k !== 'well_observed').map(([k, v]) => `${v} ${OBS_STATUS[k]?.label.toLowerCase() ?? k}`).join(' · ')}</>} />
      </div>

      <div className="grid g2" style={{ marginBottom: 16 }}>
        <Card title="Official IPC projections" sub={`IPC analysis ${L.analysis}`} right={<NatureBadge nature="official_projection" />}>
          <table className="data">
            <thead><tr><th>Projection</th><th>Period</th><th className="num">Population classified</th><th className="num">Phase 3+</th><th className="num">Share</th><th className="num">Phase 4</th><th className="num">Phase 5</th></tr></thead>
            <tbody>
              {projs.map(([k, p]) => (
                <tr key={k}><td>{k}</td><td>{p.period}</td><td className="num">{fmtPeople(p.ipc_population_analyzed)}</td>
                  <td className="num">{fmtPeople(p.ipc_phase3plus_population)}</td><td className="num">{fmtPct(p.ipc_phase3plus_share, 0)}</td>
                  <td className="num">{fmtPeople(p.ipc_phase4_population)}</td><td className="num">{fmtInt(p.ipc_phase5_population)}</td></tr>
              ))}
            </tbody>
          </table>
          <p className="small muted" style={{ marginTop: 8 }}>
            Projections classified only part of the population (areas not projected are published with zeros; THARA treats
            them as <b>not analysed</b> and computes shares over the classified population). Projection totals are therefore
            not comparable to the current-period national total.
          </p>
          <p className="small"><a href={L.source_url} target="_blank" rel="noreferrer">Source: {L.source}</a></p>
        </Card>
        <Card title="People in IPC Phase 3+ over time" sub="Official current analyses (national)" right={<NatureBadge nature="official_assessment" />}>
          <Chart option={histOpt} ariaLabel="People in IPC Phase 3+ by analysis"
            table={{ columns: ['Analysis', 'Period start', 'Phase 3+ people'], rows: hist.map((h) => [h.analysis, fmtDate(h.ps), fmtInt(h.value)]) }} />
          <p className="small muted">National coverage of IPC analyses varied between rounds; earlier rounds did not cover every locality.</p>
        </Card>
      </div>

      <div className="grid g3" style={{ marginBottom: 16 }}>
        <Card title="Model early warning" right={<NatureBadge nature="model_estimate" />}>
          {fc ? (
            <>
              <p><b>{fmtInt(fc.n_high)}</b> of {fc.n} localities have a model probability &gt; 0.8 that ≥ 20% of the population is in
                Phase 3+ in the period starting <b>{fmtDate(fc.target_period_start)}</b> (issued {fmtDate(fc.issue_date)}).</p>
              <p className="small muted">Mean estimated Phase 3+ share {fmtPct(fc.mean_point, 0)}; mean input completeness {fmtPct(fc.completeness, 0)}.</p>
              <p className="small muted">{MODEL_DISCLAIMER}</p>
              <Link to="/famine-risk">Open risk estimates →</Link>
            </>
          ) : <p className="muted">No model estimates available.</p>}
        </Card>
        <Card title="Critical data gaps" className="span2">
          <DataTable rows={o.data.critical_gaps ?? []} maxHeight={260} pageSize={12} cols={[
            { key: 'dataset_id', label: 'Dataset' }, { key: 'check_name', label: 'Check' },
            { key: 'status', label: 'Status' }, { key: 'detail', label: 'Detail' },
            { key: 'n_affected', label: 'Affected', num: true, render: (r: J) => fmtInt(r.n_affected) },
          ]} />
        </Card>
      </div>

      <Card title="Data freshness" sub="Last retrieval and latest observation per dataset">
        <DataTable rows={ds} maxHeight={360} pageSize={40} initialSort={{ key: 'dataset_id', dir: 1 }} cols={[
          { key: 'dataset_id', label: 'Dataset', render: (r: J) => <span title={r.name}>{r.dataset_id}</span> },
          { key: 'last_status', label: 'Status', render: (r: J) => r.enabled ? (r.last_status ?? 'not run') : <span className="muted">disabled ({r.access})</span> },
          { key: 'last_retrieved_at', label: 'Retrieved', render: (r: J) => daysAgo(r.last_retrieved_at) },
          { key: 'observation_end', label: 'Latest observation', render: (r: J) => fmtDate(r.observation_end) },
          { key: 'update_policy_days', label: 'Update policy', num: true, render: (r: J) => `${r.update_policy_days} d` },
          { key: 'n_observations', label: 'Observations', num: true, render: (r: J) => fmtInt(r.n_observations) },
        ]} />
      </Card>
      <p className="small muted" style={{ marginTop: 12 }}>Coverage status legend: {Object.keys(OBS_STATUS).map((k) => <span key={k} style={{ marginRight: 12 }}><ObsStatus status={k} /></span>)} · values {fmtNum(1)} = all six domains current.</p>
      <Notice kind="info">An absence of reported food insecurity is not evidence of food security. Where data are missing, THARA shows “no data” and widens uncertainty rather than assuming normal conditions.</Notice>
    </div>
  )
}
