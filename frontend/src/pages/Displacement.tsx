import { useCallback, useMemo, useState } from 'react'
import { base, Chart, line, timeAxis, valueAxis } from '../components/Chart'
import { RegionPanel } from '../components/RegionPanel'
import { SudanMap } from '../components/SudanMap'
import { Card, DataTable, ErrorBox, Loading, NatureBadge, Notice } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtDate, fmtInt, fmtNum, fmtPct, fmtPeople } from '../lib/format'
import { useLayer } from '../lib/layers'
import { scaleFor } from '../lib/scales'
import { useTheme } from '../lib/theme'
import type { Tokens } from '../lib/theme'

export default function Displacement() {
  const d = useApi<J>('/api/v1/displacement')
  const [sel, setSel] = useState<string | null>(null)
  const L = useLayer('displacement')
  const { tokens } = useTheme()
  const scale = useMemo(() => scaleFor('displacement', tokens), [tokens])

  const ops = useMemo(() => {
    const m: Record<string, [string, number][]> = {}
    for (const r of d.data?.national_series ?? []) (m[r.operation] ??= []).push([r.observation_date, r.value])
    return m
  }, [d.data])
  const opNames = Object.keys(ops)
  const natOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { axisLabel: { color: t.ink2, formatter: (v: number) => fmtPeople(v) } }),
    tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => fmtInt(v) },
    series: opNames.map((n, i) => line(n, ops[n].sort(), t.series[i], { showSymbol: true, symbolSize: 6 })),
  }), [ops, opNames.join('|')]) // eslint-disable-line react-hooks/exhaustive-deps

  const ref = useMemo(() => {
    const m: Record<string, [string, number][]> = {}
    for (const r of d.data?.refugees ?? []) (m[r.indicator] ??= []).push([r.observation_date, r.value])
    return m
  }, [d.data])
  const refNames = Object.keys(ref).slice(0, 3)
  const refOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { axisLabel: { color: t.ink2, formatter: (v: number) => fmtPeople(v) } }),
    tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => fmtInt(v) },
    series: refNames.map((n, i) => line(n.replace(/_/g, ' '), ref[n].sort(), t.series[i], { showSymbol: true, symbolSize: 6 })),
  }), [ref, refNames.join('|')]) // eslint-disable-line react-hooks/exhaustive-deps

  if (d.error) return <ErrorBox error={d.error} />
  return (
    <div>
      <div className="page-head">
        <h1>Displacement &amp; vulnerability</h1>
        <p>Internally displaced people (IOM Displacement Tracking Matrix) located by receiving locality, refugee figures (UNHCR via
          HDX HAPI), and a descriptive displacement-pressure and vulnerability index (Model F).</p>
      </div>
      <Notice kind="info">Figures are aggregated to locality level only. THARA stores no site-level, household or personal data.
        IDP share uses the pre-war COD-PS baseline population, so shares above 100% are possible in major receiving areas.</Notice>
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1.35fr) minmax(360px, 1fr)' : 'minmax(0, 1.3fr) minmax(0, 1fr)' }}>
        <Card title="IDPs as share of baseline population" sub={`latest DTM month ${L.data?.month ?? '…'}`} right={<NatureBadge nature="observed" />}>
          <SudanMap values={L.values} scale={scale} onSelect={setSel} selected={sel} short />
        </Card>
        {sel ? <RegionPanel geoId={sel} onClose={() => setSel(null)} /> : (
          <Card title="National IDP figures by DTM operation" sub="conflict-induced; operations are never summed">
            {opNames.length ? <Chart option={natOpt} ariaLabel="IDPs by DTM operation"
              table={{ columns: ['Date', 'Operation', 'IDPs'], rows: (d.data?.national_series ?? []).map((r: J) => [fmtDate(r.observation_date), r.operation, fmtInt(r.value)]) }} /> : <Loading />}
            <p className="small muted">DTM operations measure different populations (e.g. displacement since April 2023 vs the protracted
              Darfur caseload) with overlapping coverage, so totals would double count.</p>
          </Card>
        )}
      </div>
      <div className="grid g2" style={{ marginTop: 16 }}>
        <Card title="Refugees and asylum seekers" sub="UNHCR via HDX HAPI">
          {refNames.length ? <Chart option={refOpt} className="chart short" ariaLabel="Refugee figures"
            table={{ columns: ['Indicator', 'Date', 'Value'], rows: (d.data?.refugees ?? []).map((r: J) => [r.indicator, fmtDate(r.observation_date), fmtInt(r.value)]) }} /> : <p className="muted">No refugee series.</p>}
        </Card>
        <Card title="How the vulnerability index is built" sub="Model F · descriptive, not predictive">
          <p className="small">Mean of available percentile ranks across localities of: IDP share, conflict events per 100k (6 months),
            seasonal rainfall deficit, and latest IPC Phase 3+ share. The number of components available is shown; an index built from
            fewer components is less reliable. It ranks localities relative to each other and has no absolute meaning.</p>
        </Card>
      </div>
      <Card title="Localities: displacement pressure and vulnerability" sub="click a row for the locality profile">
        {!d.data ? <Loading /> : (
          <DataTable rows={d.data.localities ?? []} rowKey={(r) => r.geo_id} onRowClick={(r) => setSel(r.geo_id)} selectedKey={sel}
            initialSort={{ key: 'vulnerability_index', dir: -1 }} search={(r) => `${r.name_en} ${r.adm1_id}`} cols={[
              { key: 'name_en', label: 'Locality' },
              { key: 'idps', label: 'IDPs', num: true, render: (r: J) => fmtInt(r.idps) },
              { key: 'idp_share', label: 'IDP share', num: true, render: (r: J) => fmtPct(r.idp_share, 0) },
              { key: 'receiving_pressure_class', label: 'Pressure', render: (r: J) => r.receiving_pressure_class === 'nan' ? '—' : r.receiving_pressure_class },
              { key: 'idp_growth_6m', label: '6-m growth (log)', num: true, render: (r: J) => fmtNum(r.idp_growth_6m, 2) },
              { key: 'conflict_rate_6m', label: 'Conflict /100k', num: true, render: (r: J) => fmtNum(r.conflict_rate_6m, 1) },
              { key: 'phase3plus_share', label: 'IPC 3+', num: true, render: (r: J) => fmtPct(r.phase3plus_share, 0) },
              { key: 'vulnerability_index', label: 'Vulnerability', num: true, render: (r: J) => fmtNum(r.vulnerability_index, 2) },
              { key: 'vulnerability_components', label: 'Components', num: true },
            ]} />
        )}
      </Card>
    </div>
  )
}
