import { useCallback, useState } from 'react'
import { base, Chart, intervalPlot, line, timeAxis, valueAxis } from '../components/Chart'
import { RegionPanel } from '../components/RegionPanel'
import { SudanMap } from '../components/SudanMap'
import { Card, ErrorBox, Loading, NatureBadge, Notice, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtInt, fmtNum, fmtPeople } from '../lib/format'
import { useLayer } from '../lib/layers'
import { L, tr, useLang } from '../lib/i18n'
import { useScale } from '../lib/scales'
import type { Tokens } from '../lib/theme'

const VAR_LABEL: Record<string, string> = {
  rain_3m_pct: 'Rain, 3-month % normal', rain_season_pct: 'Rain, season % normal',
  ndvi_pct: 'NDVI % normal', ndvi_season_pct: 'NDVI, season % normal',
}

const varLabel = (v: string) => tr(VAR_LABEL[v] ?? v)

export default function Agriculture() {
  const { t } = useLang()
  const d = useApi<J>('/api/v1/agriculture/stress')
  const [layer, setLayer] = useState<'env_stress' | 'rainfall'>('env_stress')
  const [crop, setCrop] = useState<'sorghum' | 'millet' | 'wheat'>('sorghum')
  const [sel, setSel] = useState<string | null>(null)
  const Ly = useLayer(layer)
  const scale = useScale(layer)

  const nat: J[] = d.data?.national_series ?? []
  const natOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: tr('% of long-term average (locality mean)') }),
    series: [
      line(tr('Rainfall (3-month)'), nat.map((x) => [x.month, x.rain_3m_pct]), t.series[0],
        { markLine: { silent: true, symbol: 'none', lineStyle: { color: t.axis, type: 'dashed' }, data: [{ yAxis: 100 }], label: { color: t.ink2, formatter: tr('normal') } } }),
      line('NDVI', nat.map((x) => [x.month, x.ndvi_pct]), t.series[1]),
    ],
  }), [nat])

  const lag: J[] = d.data?.lag_correlations ?? []
  const lagOpt = useCallback((t: Tokens) => intervalPlot(lag.map((r) => ({
    label: tr('{v} · {m} m before', { v: varLabel(r.variable), m: r.lag_months }), mid: r.spearman_rho, lo: r.ci95_low, hi: r.ci95_high,
    tip: `<b>${varLabel(r.variable)}</b>, ${tr('{m} months before target', { m: r.lag_months })}<br/>Spearman ρ ${fmtNum(r.spearman_rho, 3)} [${fmtNum(r.ci95_low, 3)}, ${fmtNum(r.ci95_high, 3)}]<br/>n = ${r.n}`,
  })), t, tr('Spearman ρ with Δ Phase 3+ share (95% bootstrap CI)')), [lag])

  const fao: J[] = (d.data?.fao_production ?? []).filter((x: J) => x.indicator === `fao_production__${crop}`)
  const faoOpt = useCallback((t: Tokens) => {
    const former = fao.filter((x) => x.geographic_level === 'adm0_former')
    const cur = fao.filter((x) => x.geographic_level !== 'adm0_former')
    return base(t, {
      xAxis: timeAxis(t), yAxis: valueAxis(t, { name: tr('tonnes'), axisLabel: { color: t.ink2, formatter: (v: number) => fmtPeople(v) } }),
      tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => tr('{n} t', { n: fmtInt(v) }) },
      series: [
        line(tr('Sudan (former, incl. South Sudan) ≤ 2011'), former.map((x) => [x.observation_date, x.value]), t.series[1], { lineStyle: { width: 2, type: 'dashed' } }),
        line(tr('Sudan (from 2012)'), cur.map((x) => [x.observation_date, x.value]), t.series[0]),
      ],
    })
  }, [fao])

  if (d.error) return <ErrorBox error={d.error} />
  return (
    <div>
      <div className="page-head">
        <h1>{t('Agricultural & environmental stress')}</h1>
        <p>{t('Rainfall (CHIRPS) and vegetation (MODIS NDVI) anomalies aggregated to localities by WFP, an environmental stress index (Model D), their measured association with later IPC changes, and FAOSTAT crop production.')}</p>
      </div>
      <Notice kind="info"><L en={<>Low rainfall or NDVI is <b>not</b> evidence of food insecurity by itself. Conflict, displacement and market
        access dominate Sudan’s current crisis; environmental signals are one input, and their predictive association is
        measured below rather than assumed.</>}
        ar={<>انخفاض الأمطار أو مؤشر الغطاء النباتي <b>ليس</b> دليلًا بحد ذاته على انعدام الأمن الغذائي. يهيمن النزاع والنزوح وإمكانية
        الوصول إلى الأسواق على الأزمة الحالية في السودان؛ والإشارات البيئية مُدخل واحد فقط، وتُقاس قدرتها التنبؤية أدناه بدلًا من افتراضها.</>} /></Notice>
      <div className="controls">
        <Segmented label={t('Map layer')} value={layer} onChange={setLayer}
          options={[{ value: 'env_stress', label: t('Stress index') }, { value: 'rainfall', label: t('Seasonal rainfall') }]} />
        <NatureBadge nature="satellite_estimate" />
        <span className="small muted">{t('Month {m}', { m: Ly.data?.month ?? '…' })}{layer === 'env_stress' ? ` · ${t('index defined for growing season (Jun–Nov) only')}` : ''}</span>
      </div>
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1.35fr) minmax(360px, 1fr)' : '1fr' }}>
        <Card><SudanMap values={Ly.values} scale={scale} onSelect={setSel} selected={sel} short
          note={layer === 'env_stress' ? t('z-scores vs each locality’s own 2015–2022 distribution for the same month.') : undefined} /></Card>
        {sel && <RegionPanel geoId={sel} onClose={() => setSel(null)} />}
      </div>
      <div className="grid g2" style={{ marginTop: 16 }}>
        <Card title={t('National average anomalies')} sub={t('mean across localities with data')}>
          {nat.length ? <Chart option={natOpt} ariaLabel={t('National rainfall and NDVI anomalies')}
            table={{ columns: [t('Month'), t('Rain 3m %'), t('NDVI %')], rows: nat.map((x) => [x.month, fmtNum(x.rain_3m_pct, 0), fmtNum(x.ndvi_pct, 0)]) }} /> : <Loading />}
        </Card>
        <Card title={t('FAOSTAT production')} right={<Segmented label={t('Crop')} value={crop} onChange={setCrop}
          options={[{ value: 'sorghum', label: t('Sorghum') }, { value: 'millet', label: t('Millet') }, { value: 'wheat', label: t('Wheat') }]} />}>
          {fao.length ? <Chart option={faoOpt} ariaLabel={t('FAOSTAT {crop} production', { crop: t(crop[0].toUpperCase() + crop.slice(1)) })}
            table={{ columns: [t('Year'), t('Unit'), t('Tonnes')], rows: fao.map((x) => [x.observation_date.slice(0, 4), x.geographic_name, fmtInt(x.value)]) }} /> : <p className="muted">{t('No FAOSTAT series.')}</p>}
          <p className="small muted">{t('Pre-2012 figures include South Sudan and are not comparable with later years. FAOSTAT estimates for conflict years rely on limited field access.')}</p>
        </Card>
        <Card title={t('Lagged association with IPC change (Model D)')} className="span2"
          sub={t('anomaly L months before the target period vs change in Phase 3+ share between consecutive IPC rounds')}>
          {lag.length ? <Chart option={lagOpt} height={lag.length * 24 + 60} ariaLabel={t('Lag correlations')}
            table={{ columns: [t('Variable'), t('Lag (months)'), 'ρ', t('CI low'), t('CI high'), 'p', 'n'], rows: lag.map((r) => [varLabel(r.variable), r.lag_months, fmtNum(r.spearman_rho, 3), fmtNum(r.ci95_low, 3), fmtNum(r.ci95_high, 3), fmtNum(r.p_value, 4), r.n]) }} /> : <Loading />}
          <p className="small muted">{t('Associations are weak (|ρ| ≤ 0.26) and inconsistent in sign across lags. Only six IPC rounds exist, so correlations mix spatial and temporal variation and should not be read causally. Grey intervals include zero.')}</p>
        </Card>
      </div>
    </div>
  )
}
