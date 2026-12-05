import { useCallback, useState } from 'react'
import { base, Chart, intervalPlot, line, timeAxis, valueAxis } from '../components/Chart'
import { RegionPanel } from '../components/RegionPanel'
import { SudanMap } from '../components/SudanMap'
import { Card, ErrorBox, Loading, NatureBadge, Notice, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtInt, fmtNum, fmtPeople, isNum } from '../lib/format'
import { useLayer } from '../lib/layers'
import { useNames } from '../lib/names'
import { L, tr, useLang } from '../lib/i18n'
import { useScale } from '../lib/scales'
import type { Tokens } from '../lib/theme'

const VAR_LABEL: Record<string, string> = {
  rain_3m_pct: 'Rain, 3-month % normal', rain_season_pct: 'Rain, season % normal',
  ndvi_pct: 'NDVI % normal', ndvi_season_pct: 'NDVI, season % normal',
  fpar_crop_z: 'Cropland FPAR z', fpar_crop_season_z: 'Cropland FPAR z, season',
  fparc_crop_season_z: 'Cropland cumulative FPAR z', spi3_crop: 'Cropland SPI-3',
  cereal_prod_anom: 'State cereal production vs 5-year mean',
}

const VERDICT: Record<string, string> = {
  'cropland stronger': 'cropland stronger', 'all-land stronger': 'all-land stronger',
  'no detectable difference': 'no detectable difference',
}

const varLabel = (v: string) => tr(VAR_LABEL[v] ?? v)

export default function Agriculture() {
  const { t, lang } = useLang()
  const { stateName } = useNames()
  const d = useApi<J>('/api/v1/agriculture/stress')
  const [layer, setLayer] = useState<'env_stress' | 'rainfall' | 'crop_vegetation'>('env_stress')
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

  // latest agricultural year with an anomaly, per state
  const sp: J[] = d.data?.state_production ?? []
  const latestByState = Object.values(sp.filter((x) => isNum(x.log_anomaly)).reduce((m: Record<string, J>, x) => {
    if (!m[x.geo_id] || x.ag_year > m[x.geo_id].ag_year) m[x.geo_id] = x
    return m
  }, {})).sort((a, b) => a.log_anomaly - b.log_anomaly)
  const prodOpt = useCallback((t: Tokens) => intervalPlot(latestByState.map((r) => ({
    label: `${stateName(r.name_en, r.geo_id)} · ${r.ag_year}`, mid: Math.expm1(r.log_anomaly) * 100, lo: Math.expm1(r.log_anomaly) * 100, hi: Math.expm1(r.log_anomaly) * 100,
    tip: `<b>${stateName(r.name_en, r.geo_id)}</b>, ${r.ag_year}<br/>${tr('{t} t vs {b} t (previous 5-year mean)', { t: fmtInt(r.compared_tonnes), b: fmtInt(r.baseline_tonnes) })}<br/>${tr('crops compared: {c}', { c: r.crops })}`,
  })), t, tr('% change vs previous 5-year mean (sorghum + millet)')), [latestByState, lang]) // eslint-disable-line react-hooks/exhaustive-deps
  const cmp: J[] = d.data?.mask_comparison ?? []

  if (d.error) return <ErrorBox error={d.error} />
  return (
    <div>
      <div className="page-head">
        <h1>{t('Agricultural & environmental stress')}</h1>
        <p>{t('Rainfall (CHIRPS) and vegetation (MODIS NDVI) anomalies aggregated to localities by WFP, an environmental stress index (Model D), their measured association with later IPC changes, and FAOSTAT crop production.')}</p>
        <p>{t('Cropland-only indicators come from the JRC ASAP system (vegetation and rainfall averaged over the ASAP crop mask). State crop production comes from Ministry of Agriculture and FAO crop assessment figures compiled by FEWS NET.')}</p>
      </div>
      <Notice kind="info"><L en={<>Low rainfall or NDVI is <b>not</b> evidence of food insecurity by itself. Conflict, displacement and market
        access dominate Sudan’s current crisis; environmental signals are one input, and their predictive association is
        measured below rather than assumed.</>}
        ar={<>انخفاض الأمطار أو مؤشر الغطاء النباتي <b>ليس</b> دليلًا بحد ذاته على انعدام الأمن الغذائي. يهيمن النزاع والنزوح وإمكانية
        الوصول إلى الأسواق على الأزمة الحالية في السودان؛ والإشارات البيئية مُدخل واحد فقط، وتُقاس قدرتها التنبؤية أدناه بدلًا من افتراضها.</>} /></Notice>
      <div className="controls">
        <Segmented label={t('Map layer')} value={layer} onChange={setLayer}
          options={[{ value: 'env_stress', label: t('Stress index') }, { value: 'rainfall', label: t('Seasonal rainfall') }, { value: 'crop_vegetation', label: t('Cropland vegetation') }]} />
        <NatureBadge nature="satellite_estimate" />
        <span className="small muted">{t('Month {m}', { m: Ly.data?.month ?? '…' })}{layer === 'env_stress' ? ` · ${t('index defined for growing season (Jun–Nov) only')}` : ''}</span>
      </div>
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1.35fr) minmax(360px, 1fr)' : '1fr' }}>
        <Card><SudanMap values={Ly.values} scale={scale} onSelect={setSel} selected={sel} short
          note={layer === 'env_stress' ? t('z-scores vs each locality’s own 2015–2022 distribution for the same month.')
            : layer === 'crop_vegetation' ? t('Jul–Oct mean FPAR z-score on cropland only (JRC ASAP crop mask). Grey: no cropland in the mask.') : undefined} /></Card>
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
        <Card title={t('State production of sorghum and millet')} className="span2"
          sub={t('latest agricultural year per state vs the mean of the previous five years; current state boundaries only (2013 onwards)')}>
          {latestByState.length ? <Chart option={prodOpt} height={latestByState.length * 24 + 60} ariaLabel={t('State cereal production anomaly')}
            table={{ columns: [t('State'), t('Year'), t('Tonnes'), t('5-year mean'), t('Change'), t('Crops')], rows: latestByState.map((r) => [stateName(r.name_en, r.geo_id), r.ag_year, fmtInt(r.compared_tonnes), fmtInt(r.baseline_tonnes), `${fmtNum(Math.expm1(r.log_anomaly) * 100, 0)}%`, r.crops]) }} />
            : <p className="muted">{t('No state production series.')}</p>}
          <p className="small muted">{t('Official estimates (Federal Ministry of Agriculture and Forestry; FAO CFSAM) via FEWS NET. War-time figures rely on limited field access. A crop counts only if reported in that year and in at least three of the five previous years, so missing reports are never read as zero harvest.')}</p>
        </Card>
        <Card title={t('Does the crop mask help? (Model D)')} className="span2"
          sub={t('Spearman ρ with the change in Phase 3+ share, all-land vs cropland-only indicator on the same locality-rounds')}>
          {cmp.length ? (
            <table className="data">
              <thead><tr><th>{t('All-land indicator')}</th><th>{t('Cropland indicator')}</th><th className="num">{t('Lag (months)')}</th><th className="num">n</th>
                <th className="num">{t('ρ all land')}</th><th className="num">{t('ρ cropland')}</th><th className="num">{t('Gain in |ρ| (95% CI)')}</th><th>{t('Verdict')}</th></tr></thead>
              <tbody>{cmp.map((r) => (
                <tr key={`${r.all_land_variable}-${r.lag_months}`}>
                  <td>{varLabel(r.all_land_variable)}</td><td>{varLabel(r.cropland_variable)}</td><td className="num">{r.lag_months}</td><td className="num">{r.n}</td>
                  <td className="num">{fmtNum(r.rho_all_land, 3)}</td><td className="num">{fmtNum(r.rho_cropland, 3)}</td>
                  <td className="num">{fmtNum(r.abs_rho_gain, 3)} [{fmtNum(r.gain_ci95_low, 3)}, {fmtNum(r.gain_ci95_high, 3)}]</td>
                  <td>{t(VERDICT[r.verdict] ?? r.verdict)}</td>
                </tr>))}</tbody>
            </table>) : <p className="muted">{t('Cropland indicators not available.')}</p>}
          <p className="small muted">{t('A confidence interval that includes zero means masking to cropland does not measurably change the association. Neither version is used as a forecasting input.')}</p>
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
