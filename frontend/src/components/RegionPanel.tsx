import { useCallback } from 'react'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtDate, fmtInt, fmtNum, fmtPct, fmtProb, isNum } from '../lib/format'
import type { Tokens } from '../lib/theme'
import { base, Chart, line, timeAxis, valueAxis } from './Chart'
import { Card, ErrorBox, Loading, NatureBadge, ObsStatus } from './ui'

const VALIDITY_ORDER = ['current', 'first projection', 'second projection', 'projection']

export function RegionPanel({ geoId, onClose }: { geoId: string; onClose?: () => void }) {
  const r = useApi<J>(`/api/v1/regions/${geoId}`)

  const ipc = (r.data?.ipc_history ?? []).filter((x: J) => x.indicator === 'ipc_phase3plus_share' && isNum(x.value))
  const byValidity: Record<string, [string, number][]> = {}
  for (const x of ipc) (byValidity[x.validity] ??= []).push([x.ps, x.value])
  const validities = VALIDITY_ORDER.filter((v) => byValidity[v])

  const ipcOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t),
    yAxis: valueAxis(t, { max: 1, axisLabel: { color: t.ink2, formatter: (v: number) => `${v * 100}%` } }),
    tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => fmtPct(v) },
    series: validities.map((v, i) => line(v === 'current' ? 'Official current analysis' : `Official ${v}`,
      byValidity[v].sort(), t.series[i], { showSymbol: true, lineStyle: { width: 2, type: v === 'current' ? 'solid' : 'dashed' } })),
  }), [validities.join('|'), ipc.length]) // eslint-disable-line react-hooks/exhaustive-deps

  const ind = r.data?.indicators ?? []
  const envOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: '% of long-term average' }),
    series: [
      line('Seasonal rainfall', ind.map((x: J) => [x.month, x.rain_season_pct]), t.series[0]),
      line('Seasonal NDVI', ind.map((x: J) => [x.month, x.ndvi_season_pct]), t.series[1]),
    ],
  }), [ind])
  const conflictOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: 'events, trailing 6 months' }),
    series: [line('Political-violence events (6 m)', ind.map((x: J) => [x.month, x.conflict_events_6m]), t.series[0])],
    legend: { show: false },
  }), [ind])

  if (r.error) return <ErrorBox error={r.error} />
  if (!r.data) return <Loading what="region" />
  const u = r.data.unit
  const cov = r.data.coverage
  const official = (r.data.ipc_history ?? []).filter((x: J) => x.indicator === 'ipc_area_phase_official')
  return (
    <div className="grid" style={{ gap: 12 }}>
      <Card title={u.name_en} sub={`${u.adm1_name} · ${u.geo_id} · ${u.name_ar ?? ''}`}
        right={onClose && <button onClick={onClose} aria-label="Close region panel">✕</button>}>
        <dl className="kv">
          <dt>Baseline population</dt><dd>{fmtInt(u.population)} <span className="muted small">(COD-PS {u.population_year}; predates 2023 displacement)</span></dd>
          <dt>Area</dt><dd>{fmtInt(u.area_km2)} km²</dd>
          <dt>Data coverage</dt><dd><ObsStatus status={cov?.observation_status} /> {cov?.missing_domains ? <span className="muted small">missing/stale: {cov.missing_domains}</span> : null}</dd>
          {official.length > 0 && <><dt>Official IPC phase</dt><dd>Phase {official[official.length - 1].value} ({official[official.length - 1].analysis}) <NatureBadge nature="official_assessment" /></dd></>}
        </dl>
      </Card>
      <Card title="IPC Phase 3+ share over time" sub={`${ipc.length} published values`}>
        {ipc.length ? (
          <Chart option={ipcOpt} className="chart short" ariaLabel={`IPC Phase 3+ share history for ${u.name_en}`}
            table={{ columns: ['Analysis', 'Validity', 'Period start', 'Unit', 'Phase 3+'], rows: ipc.map((x: J) => [x.analysis, x.validity, x.ps, x.geographic_name, fmtPct(x.value)]) }} />
        ) : <p className="muted">No IPC analysis published for this locality.</p>}
        <p className="small muted">Where the IPC analysed several localities together, the area value is shown (unit column in table view).</p>
      </Card>
      <Card title="Model estimates" right={<NatureBadge nature="model_estimate" />}>
        {(r.data.forecasts ?? []).length === 0 ? <p className="muted">No model estimates.</p> : (
          <table className="data">
            <thead><tr><th>Model</th><th>Target period</th><th className="num">Point</th><th className="num">Interval</th><th className="num">P(≥20%)</th><th>Inputs</th></tr></thead>
            <tbody>
              {r.data.forecasts.map((f: J) => (
                <tr key={f.model_id}>
                  <td>{f.model_id.replace('model_', '').replace(/_/g, ' ')}</td>
                  <td>{fmtDate(f.target_period_start)}</td>
                  <td className="num">{f.target?.includes('share') ? fmtPct(f.point) : fmtNum(f.point)}</td>
                  <td className="num">{isNum(f.lower) ? `${fmtPct(f.lower, 0)}–${fmtPct(f.upper, 0)} (${Math.round(f.interval_level * 100)}%)` : '—'}</td>
                  <td className="num">{fmtProb(f.probabilities?.p_share_ge_20pct)}</td>
                  <td className="small">{fmtPct(f.data_completeness, 0)} complete</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      {ind.length > 0 && (
        <Card title="Environmental conditions" sub="CHIRPS rainfall & MODIS NDVI (WFP aggregates)">
          <Chart option={envOpt} className="chart short" ariaLabel="Seasonal rainfall and NDVI"
            table={{ columns: ['Month', 'Rain % normal', 'NDVI % normal'], rows: ind.map((x: J) => [x.month, fmtNum(x.rain_season_pct, 0), fmtNum(x.ndvi_season_pct, 0)]) }} />
        </Card>
      )}
      {ind.length > 0 && (
        <Card title="Conflict events" sub="ACLED-derived counts via HDX HAPI (aggregated)">
          <Chart option={conflictOpt} className="chart short" ariaLabel="Conflict events"
            table={{ columns: ['Month', 'Events (6 m)'], rows: ind.map((x: J) => [x.month, x.conflict_events_6m]) }} />
        </Card>
      )}
      <Card title="Sources">
        <ul className="small" style={{ margin: 0, paddingLeft: 18 }}>
          {(r.data.sources ?? []).map((s: J) => <li key={s.dataset_id}><a href={s.original_url} target="_blank" rel="noreferrer">{s.name}</a> <span className="muted">({s.license})</span></li>)}
        </ul>
      </Card>
    </div>
  )
}
