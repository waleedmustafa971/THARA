import { useCallback, useMemo, useState } from 'react'
import { base, Chart, intervalPlot, line, timeAxis, valueAxis } from '../components/Chart'
import { RegionPanel } from '../components/RegionPanel'
import { SudanMap } from '../components/SudanMap'
import { Card, ErrorBox, Loading, NatureBadge, Notice, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtInt, fmtNum } from '../lib/format'
import { useLayer } from '../lib/layers'
import { scaleFor } from '../lib/scales'
import { useTheme } from '../lib/theme'
import type { Tokens } from '../lib/theme'

const VAR_LABEL: Record<string, string> = {
  rain_3m_pct: 'Rain, 3-month % normal', rain_season_pct: 'Rain, season % normal',
  ndvi_pct: 'NDVI % normal', ndvi_season_pct: 'NDVI, season % normal',
}

export default function Agriculture() {
  const d = useApi<J>('/api/v1/agriculture/stress')
  const [layer, setLayer] = useState<'env_stress' | 'rainfall'>('env_stress')
  const [crop, setCrop] = useState<'sorghum' | 'millet' | 'wheat'>('sorghum')
  const [sel, setSel] = useState<string | null>(null)
  const L = useLayer(layer)
  const { tokens } = useTheme()
  const scale = useMemo(() => scaleFor(layer, tokens), [layer, tokens])

  const nat: J[] = d.data?.national_series ?? []
  const natOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: '% of long-term average (locality mean)' }),
    series: [
      line('Rainfall (3-month)', nat.map((x) => [x.month, x.rain_3m_pct]), t.series[0],
        { markLine: { silent: true, symbol: 'none', lineStyle: { color: t.axis, type: 'dashed' }, data: [{ yAxis: 100 }], label: { color: t.ink2, formatter: 'normal' } } }),
      line('NDVI', nat.map((x) => [x.month, x.ndvi_pct]), t.series[1]),
    ],
  }), [nat])

  const lag: J[] = d.data?.lag_correlations ?? []
  const lagOpt = useCallback((t: Tokens) => intervalPlot(lag.map((r) => ({
    label: `${VAR_LABEL[r.variable] ?? r.variable} · ${r.lag_months} m before`, mid: r.spearman_rho, lo: r.ci95_low, hi: r.ci95_high,
    tip: `<b>${VAR_LABEL[r.variable]}</b>, ${r.lag_months} months before target<br/>Spearman ρ ${fmtNum(r.spearman_rho, 3)} [${fmtNum(r.ci95_low, 3)}, ${fmtNum(r.ci95_high, 3)}]<br/>n = ${r.n}`,
  })), t, 'Spearman ρ with Δ Phase 3+ share (95% bootstrap CI)'), [lag])

  const fao: J[] = (d.data?.fao_production ?? []).filter((x: J) => x.indicator === `fao_production__${crop}`)
  const faoOpt = useCallback((t: Tokens) => {
    const former = fao.filter((x) => x.geographic_level === 'adm0_former')
    const cur = fao.filter((x) => x.geographic_level !== 'adm0_former')
    return base(t, {
      xAxis: timeAxis(t), yAxis: valueAxis(t, { name: 'tonnes', axisLabel: { color: t.ink2, formatter: (v: number) => `${v / 1e6}M` } }),
      tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => `${fmtInt(v)} t` },
      series: [
        line('Sudan (former, incl. South Sudan) ≤ 2011', former.map((x) => [x.observation_date, x.value]), t.series[1], { lineStyle: { width: 2, type: 'dashed' } }),
        line('Sudan (from 2012)', cur.map((x) => [x.observation_date, x.value]), t.series[0]),
      ],
    })
  }, [fao])

  if (d.error) return <ErrorBox error={d.error} />
  return (
    <div>
      <div className="page-head">
        <h1>Agricultural &amp; environmental stress</h1>
        <p>Rainfall (CHIRPS) and vegetation (MODIS NDVI) anomalies aggregated to localities by WFP, an environmental stress
          index (Model D), their measured association with later IPC changes, and FAOSTAT crop production.</p>
      </div>
      <Notice kind="info">Low rainfall or NDVI is <b>not</b> evidence of food insecurity by itself. Conflict, displacement and market
        access dominate Sudan’s current crisis; environmental signals are one input, and their predictive association is
        measured below rather than assumed.</Notice>
      <div className="controls">
        <Segmented label="Map layer" value={layer} onChange={setLayer}
          options={[{ value: 'env_stress', label: 'Stress index' }, { value: 'rainfall', label: 'Seasonal rainfall' }]} />
        <NatureBadge nature="satellite_estimate" />
        <span className="small muted">Month {L.data?.month ?? '…'}{layer === 'env_stress' ? ' · index defined for growing season (Jun–Nov) only' : ''}</span>
      </div>
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1.35fr) minmax(360px, 1fr)' : '1fr' }}>
        <Card><SudanMap values={L.values} scale={scale} onSelect={setSel} selected={sel} short
          note={layer === 'env_stress' ? 'z-scores vs each locality’s own 2015–2022 distribution for the same month.' : undefined} /></Card>
        {sel && <RegionPanel geoId={sel} onClose={() => setSel(null)} />}
      </div>
      <div className="grid g2" style={{ marginTop: 16 }}>
        <Card title="National average anomalies" sub="mean across localities with data">
          {nat.length ? <Chart option={natOpt} ariaLabel="National rainfall and NDVI anomalies"
            table={{ columns: ['Month', 'Rain 3m %', 'NDVI %'], rows: nat.map((x) => [x.month, fmtNum(x.rain_3m_pct, 0), fmtNum(x.ndvi_pct, 0)]) }} /> : <Loading />}
        </Card>
        <Card title="FAOSTAT production" right={<Segmented label="Crop" value={crop} onChange={setCrop}
          options={[{ value: 'sorghum', label: 'Sorghum' }, { value: 'millet', label: 'Millet' }, { value: 'wheat', label: 'Wheat' }]} />}>
          {fao.length ? <Chart option={faoOpt} ariaLabel={`FAOSTAT ${crop} production`}
            table={{ columns: ['Year', 'Unit', 'Tonnes'], rows: fao.map((x) => [x.observation_date.slice(0, 4), x.geographic_name, fmtInt(x.value)]) }} /> : <p className="muted">No FAOSTAT series.</p>}
          <p className="small muted">Pre-2012 figures include South Sudan and are not comparable with later years. FAOSTAT estimates for
            conflict years rely on limited field access.</p>
        </Card>
        <Card title="Lagged association with IPC change (Model D)" className="span2"
          sub="anomaly L months before the target period vs change in Phase 3+ share between consecutive IPC rounds">
          {lag.length ? <Chart option={lagOpt} height={lag.length * 24 + 60} ariaLabel="Lag correlations"
            table={{ columns: ['Variable', 'Lag (months)', 'ρ', 'CI low', 'CI high', 'p', 'n'], rows: lag.map((r) => [VAR_LABEL[r.variable], r.lag_months, fmtNum(r.spearman_rho, 3), fmtNum(r.ci95_low, 3), fmtNum(r.ci95_high, 3), fmtNum(r.p_value, 4), r.n]) }} /> : <Loading />}
          <p className="small muted">Associations are weak (|ρ| ≤ 0.26) and inconsistent in sign across lags. Only six IPC rounds exist,
            so correlations mix spatial and temporal variation and should not be read causally. Grey intervals include zero.</p>
        </Card>
      </div>
    </div>
  )
}
