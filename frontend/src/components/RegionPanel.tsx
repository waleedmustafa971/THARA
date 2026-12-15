import { useCallback } from 'react'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtDate, fmtInt, fmtNum, fmtPct, fmtProb, isNum } from '../lib/format'
import { analysisLabel, tr, tx, useLang } from '../lib/i18n'
import { useNames } from '../lib/names'
import type { Tokens } from '../lib/theme'
import { base, Chart, line, timeAxis, valueAxis } from './Chart'
import { Card, ErrorBox, Loading, NatureBadge, ObsStatus } from './ui'

const VALIDITY_ORDER = ['current', 'first projection', 'second projection', 'projection']

const NUTRITION_LABEL: Record<string, string> = {
  s3m_wasting_whz: 'Wasting (WHZ < −2)', s3m_severe_wasting_whz: 'Severe wasting (WHZ < −3)',
  s3m_gam_muac: 'Acute malnutrition by MUAC (< 125 mm)', s3m_sam_muac: 'Severe acute malnutrition by MUAC (< 115 mm)',
  s3m_oedema: 'Oedema', s3m_stunting_haz: 'Stunting (HAZ < −2)', s3m_underweight_waz: 'Underweight (WAZ < −2)',
  s3m_carer_muac_lt210: 'Carers with MUAC < 210 mm',
  nutrition_u5_gam_caseload: 'Global acute malnutrition', nutrition_u5_sam_caseload: 'Severe acute malnutrition',
  nutrition_u5_mam_caseload: 'Moderate acute malnutrition',
}

const VALIDITY_LABEL: Record<string, string> = {
  current: 'Official current analysis', 'first projection': 'Official first projection',
  'second projection': 'Official second projection', projection: 'Official projection',
}

export function RegionPanel({ geoId, onClose }: { geoId: string; onClose?: () => void }) {
  const r = useApi<J>(`/api/v1/regions/${geoId}`)
  const { t, lang } = useLang()
  const { stateName } = useNames()

  const ipc = (r.data?.ipc_history ?? []).filter((x: J) => x.indicator === 'ipc_phase3plus_share' && isNum(x.value))
  const byValidity: Record<string, [string, number][]> = {}
  for (const x of ipc) (byValidity[x.validity] ??= []).push([x.ps, x.value])
  const validities = VALIDITY_ORDER.filter((v) => byValidity[v])

  const ipcOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t),
    yAxis: valueAxis(t, { max: 1, axisLabel: { color: t.ink2, formatter: (v: number) => `${v * 100}%` } }),
    tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => fmtPct(v) },
    series: validities.map((v, i) => line(tr(VALIDITY_LABEL[v] ?? v),
      byValidity[v].sort(), t.series[i], { showSymbol: true, lineStyle: { width: 2, type: v === 'current' ? 'solid' : 'dashed' } })),
  }), [validities.join('|'), ipc.length, lang]) // eslint-disable-line react-hooks/exhaustive-deps

  const ind = r.data?.indicators ?? []
  const envOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: tr('% of long-term average') }),
    series: [
      line(tr('Seasonal rainfall'), ind.map((x: J) => [x.month, x.rain_season_pct]), t.series[0]),
      line(tr('Seasonal NDVI'), ind.map((x: J) => [x.month, x.ndvi_season_pct]), t.series[1]),
    ],
  }), [ind, lang]) // eslint-disable-line react-hooks/exhaustive-deps
  const conflictOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: tr('events, trailing 6 months') }),
    series: [line(tr('Political-violence events (6 m)'), ind.map((x: J) => [x.month, x.conflict_events_6m]), t.series[0])],
    legend: { show: false },
  }), [ind, lang]) // eslint-disable-line react-hooks/exhaustive-deps

  if (r.error) return <div className="region-panel"><ErrorBox error={r.error} /></div>
  if (!r.data) return <div className="region-panel"><Loading what="region" /></div>
  const nut: J[] = r.data.nutrition ?? []
  const s3m = nut.filter((x) => x.dataset_id === 's3m_ii_sdn_2018')
  const gam = nut.filter((x) => x.dataset_id === 'unicef_gam_caseload_sdn')
  const gamYears = [...new Set(gam.map((x) => String(x.ps).slice(0, 4)))].sort()
  const lastInd = [...ind].reverse()
  const cropShare = ind.find((x: J) => isNum(x.cropland_share))?.cropland_share
  const cropVeg = lastInd.find((x: J) => isNum(x.fpar_crop_season_z))
  const prodAnom = lastInd.find((x: J) => isNum(x.cereal_prod_anom))
  const u = r.data.unit
  const cov = r.data.coverage
  const official = (r.data.ipc_history ?? []).filter((x: J) => x.indicator === 'ipc_area_phase_official')
  const name = lang === 'ar' ? u.name_ar ?? u.name_en : u.name_en
  const other = lang === 'ar' ? u.name_en : u.name_ar ?? ''
  const last = official[official.length - 1]
  return (
    <div className="grid region-panel" style={{ gap: 12 }}>
      <Card title={name} sub={`${stateName(u.adm1_name, u.adm1_id)} · ${u.geo_id} · ${other}`}
        right={onClose && <button onClick={onClose} aria-label={t('Close region panel')}>✕</button>}>
        <dl className="kv">
          <dt>{t('Baseline population')}</dt><dd>{fmtInt(u.population)} <span className="muted small">{t('(COD-PS {year}; predates 2023 displacement)', { year: u.population_year })}</span></dd>
          <dt>{t('Area')}</dt><dd>{fmtInt(u.area_km2)} {t('km²')}</dd>
          <dt>{t('Data coverage')}</dt><dd><ObsStatus status={cov?.observation_status} /> {cov?.missing_domains ? <span className="muted small">{t('missing/stale: {d}', { d: domains(cov.missing_domains) })}</span> : null}</dd>
          {official.length > 0 && <><dt>{t('Official IPC phase')}</dt><dd>{t('Phase {p}', { p: last.value })} ({analysisLabel(last.analysis)}) <NatureBadge nature="official_assessment" /></dd></>}
        </dl>
      </Card>
      <Card title={t('IPC Phase 3+ share over time')} sub={t('{n} published values', { n: ipc.length })}>
        {ipc.length ? (
          <Chart option={ipcOpt} className="chart short" ariaLabel={t('IPC Phase 3+ share history for {name}', { name })}
            table={{ columns: [t('Analysis'), t('Validity'), t('Period start'), t('Unit'), t('Phase 3+')], rows: ipc.map((x: J) => [analysisLabel(x.analysis), tx(x.validity), x.ps, x.geographic_name, fmtPct(x.value)]) }} />
        ) : <p className="muted">{t('No IPC analysis published for this locality.')}</p>}
        <p className="small muted">{t('Where the IPC analysed several localities together, the area value is shown (unit column in table view).')}</p>
      </Card>
      <Card title={t('Model estimates')} right={<NatureBadge nature="model_estimate" />}>
        {(r.data.forecasts ?? []).length === 0 ? <p className="muted">{t('No model estimates.')}</p> : (
          <table className="data">
            <thead><tr><th>{t('Model')}</th><th>{t('Target period')}</th><th className="num">{t('Point')}</th><th className="num">{t('Interval')}</th><th className="num">P(≥20%)</th><th>{t('Inputs')}</th></tr></thead>
            <tbody>
              {r.data.forecasts.map((f: J) => (
                <tr key={f.model_id}>
                  <td dir="ltr">{f.model_id.replace('model_', '').replace(/_/g, ' ')}</td>
                  <td>{fmtDate(f.target_period_start)}</td>
                  <td className="num">{f.target?.includes('share') ? fmtPct(f.point) : fmtNum(f.point)}</td>
                  <td className="num">{isNum(f.lower) ? `${fmtPct(f.lower, 0)}–${fmtPct(f.upper, 0)} (${Math.round(f.interval_level * 100)}%)` : '—'}</td>
                  <td className="num">{fmtProb(f.probabilities?.p_share_ge_20pct)}</td>
                  <td className="small">{t('{p} complete', { p: fmtPct(f.data_completeness, 0) })}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
      {ind.length > 0 && (
        <Card title={t('Environmental conditions')} sub={t('CHIRPS rainfall & MODIS NDVI (WFP aggregates)')}>
          <Chart option={envOpt} className="chart short" ariaLabel={t('Seasonal rainfall and NDVI')}
            table={{ columns: [t('Month'), t('Rain % normal'), t('NDVI % normal')], rows: ind.map((x: J) => [x.month, fmtNum(x.rain_season_pct, 0), fmtNum(x.ndvi_season_pct, 0)]) }} />
        </Card>
      )}
      {(isNum(cropShare) || cropVeg || prodAnom) && (
        <Card title={t('Cropland and harvest')} sub={t('JRC ASAP crop mask; state production via FEWS NET')}>
          <dl className="kv">
            <dt>{t('Cropland share of area')}</dt><dd>{isNum(cropShare) ? fmtPct(cropShare, 0) : '—'}</dd>
            <dt>{t('Cropland vegetation, latest season')}</dt><dd>{cropVeg ? <>{fmtNum(cropVeg.fpar_crop_season_z, 2)} <span className="muted small">{t('z-score, as of {m}', { m: String(cropVeg.month).slice(0, 7) })}</span></> : '—'}</dd>
            <dt>{t('State sorghum + millet production')}</dt><dd>{prodAnom ? <>{`${fmtNum(Math.expm1(prodAnom.cereal_prod_anom) * 100, 0)}%`} <span className="muted small">{t('vs previous 5-year mean (state level)')}</span></> : '—'}</dd>
          </dl>
        </Card>
      )}
      {(s3m.length > 0 || gam.length > 0) && (
        <Card title={t('Child nutrition')} right={<NatureBadge nature={s3m.length ? 'observed' : 'planning_figure'} />}>
          {s3m.length > 0 && <>
            <p className="small muted">{t('S3M II survey, 2018: measured before the April 2023 war. A baseline, not current status.')}</p>
            <table className="data">
              <thead><tr><th>{t('Indicator')}</th><th className="num">{t('Estimate')}</th><th className="num">{t('95% interval')}</th></tr></thead>
              <tbody>{s3m.map((x) => <tr key={x.indicator}><td>{tr(NUTRITION_LABEL[x.indicator] ?? x.indicator)}</td>
                <td className="num">{isNum(x.value) ? `${fmtNum(x.value, 1)}%` : '—'}</td>
                <td className="num">{isNum(x.ci95_low) ? `${fmtNum(x.ci95_low, 1)}–${fmtNum(x.ci95_high, 1)}%` : '—'}</td></tr>)}</tbody>
            </table></>}
          {gam.length > 0 && <>
            <p className="small muted" style={{ marginTop: 10 }}>{t('Children under 5 with acute malnutrition: Nutrition Cluster planning caseloads (estimates, not survey results; years are not directly comparable).')}</p>
            <table className="data">
              <thead><tr><th>{t('Indicator')}</th>{gamYears.map((y) => <th key={y} className="num">{y}</th>)}</tr></thead>
              <tbody>{['nutrition_u5_gam_caseload', 'nutrition_u5_sam_caseload', 'nutrition_u5_mam_caseload'].map((k) => (
                <tr key={k}><td>{tr(NUTRITION_LABEL[k])}</td>{gamYears.map((y) => {
                  const v = gam.find((x) => x.indicator === k && String(x.ps).startsWith(y))
                  return <td key={y} className="num">{v && isNum(v.value) ? fmtInt(v.value) : '—'}</td>
                })}</tr>))}</tbody>
            </table></>}
        </Card>
      )}
      {ind.length > 0 && (
        <Card title={t('Conflict events')} sub={t('ACLED-derived counts via HDX HAPI (aggregated)')}>
          <Chart option={conflictOpt} className="chart short" ariaLabel={t('Conflict events')}
            table={{ columns: [t('Month'), t('Events (6 m)')], rows: ind.map((x: J) => [x.month, x.conflict_events_6m]) }} />
        </Card>
      )}
      <AccessCard a={r.data.access} population={u.population} />
      <IncidentsCard rows={r.data.verified_incidents ?? []} />
      <Card title={t('Sources')}>
        <ul className="small" style={{ margin: 0, paddingInlineStart: 18 }}>
          {(r.data.sources ?? []).map((s: J) => <li key={s.dataset_id}><a href={s.original_url} target="_blank" rel="noreferrer">{s.name}</a> <span className="muted">({s.license})</span></li>)}
        </ul>
      </Card>
    </div>
  )
}

const SIGNAL_LABEL: Record<string, string> = {
  partners_falling: 'Organisations reporting fell by 30% or more',
  no_health_partner: 'No health organisation reporting for 3 months',
  health_attacks_rising: 'Attacks on health care rising in the state',
  aid_workers_attacked: 'Aid workers attacked in the state',
  far_from_hospital: 'Under a quarter of people within 1 hour of a hospital',
}

/** Health and humanitarian access for one locality (THARA questions 4 and 5). */
function AccessCard({ a, population }: { a: J | undefined; population: number | null }) {
  const { t, lang } = useLang()
  const series: J[] = (a?.series ?? []).filter((x: J) => isNum(x.partners_all))
  const opt = useCallback((tk: Tokens) => base(tk, {
    xAxis: timeAxis(tk), yAxis: valueAxis(tk, { minInterval: 1 }),
    series: [line(tr('Any cluster'), series.map((x) => [x.month, x.partners_all]), tk.series[0], { showSymbol: true, symbolSize: 5 }),
      line(tr('Health'), series.map((x) => [x.month, x.partners_health]), tk.series[1], { showSymbol: true, symbolSize: 5 })],
  }), [series.length, lang]) // eslint-disable-line react-hooks/exhaustive-deps
  if (!a) return null
  const w = a.watch
  const flags: string[] = w?.flags ? String(w.flags).split(',') : []
  return (
    <Card title={t('Health and humanitarian access')} sub={t('Warning signals (Model I) · OCHA 3W, Insecurity Insight, HeiGIT')} right={<NatureBadge nature="derived" />}>
      <dl className="kv">
        <dt>{t('Watch level')}</dt><dd>{w ? <>{tx(w.watch_level)} <span className="muted small">{t('{f} of {n} observed signals raised', { f: w.n_flags, n: w.n_signals_observed })}</span></> : '—'}</dd>
        <dt>{t('Hospital within 1 hour')}</dt><dd>{isNum(a.hospital_60) ? fmtPct(a.hospital_60, 0) : '—'} <span className="muted small">{t('potential, pre-war map')}</span></dd>
        <dt>{t('Primary health care within 1 hour')}</dt><dd>{isNum(a.phc_60) ? fmtPct(a.phc_60, 0) : '—'}</dd>
        <dt>{t('Population, WorldPop')}</dt><dd>{fmtInt(a.population_worldpop)} <span className="muted small">{isNum(a.worldpop_to_codps) ? t('{r}× the COD-PS figure ({p})', { r: fmtNum(a.worldpop_to_codps, 2), p: fmtInt(population) }) : ''}</span></dd>
      </dl>
      {flags.length > 0 && <ul className="small" style={{ margin: '8px 0', paddingInlineStart: 18 }}>{flags.map((f) => <li key={f}>{tr(SIGNAL_LABEL[f] ?? f)}</li>)}</ul>}
      {series.length > 0 && <Chart option={opt} className="chart short" ariaLabel={t('Organisations reporting activity')}
        table={{ columns: [t('Month'), t('Any cluster'), t('Health')], rows: series.map((x) => [String(x.month).slice(0, 7), fmtInt(x.partners_all), fmtInt(x.partners_health)]) }} />}
      <p className="small muted">{t('Organisations that reported activities here each month (OCHA 3W). Fewer can mean withdrawal, lost access or late reports. Attack counts are for the whole state.')}</p>
    </Card>
  )
}

const SOURCE_LABEL: Record<string, string> = {
  'CIR Verified': 'CIR (verified open-source media)', 'Partner Data': 'C4ADS partner network', Satellite: 'Satellite imagery',
  Testimony: 'Witness testimony', Anonymous: 'Anonymous report',
}

/** Sudan Shahid documented incidents for one locality: recent months and the split by source. */
function IncidentsCard({ rows }: { rows: J[] }) {
  const { t } = useLang()
  if (!rows.length) return null
  const lastMonth = String(rows[rows.length - 1].month).slice(0, 7)
  const cutoff = new Date(`${lastMonth}-01`)
  cutoff.setMonth(cutoff.getMonth() - 11)
  const recent = rows.filter((x) => new Date(x.month) >= cutoff)
  const total = rows.reduce((a, x) => a + (x.incidents ?? 0), 0)
  return (
    <Card title={t('Documented incidents')} sub={t('Verified photos, videos and satellite images (Sudan Shahid: CIR, C4ADS partners)')} right={<NatureBadge nature="observed" />}>
      <dl className="kv">
        <dt>{t('Since April 2023')}</dt><dd>{fmtInt(total)}</dd>
        <dt>{t('Most recent')}</dt><dd>{lastMonth}</dd>
      </dl>
      {recent.length > 0 && (
        <table className="data">
          <thead><tr><th>{t('Month')}</th><th className="num">{t('Incidents')}</th><th>{t('Source')}</th></tr></thead>
          <tbody>{[...recent].reverse().map((x) => (
            <tr key={x.month}><td>{String(x.month).slice(0, 7)}</td><td className="num">{fmtInt(x.incidents)}</td>
              <td className="small">{Object.entries(x.by_source ?? {}).map(([k, v]) => `${tx(SOURCE_LABEL[k] ?? k)} ${v}`).join(' · ')}</td></tr>
          ))}</tbody>
        </table>
      )}
      <p className="small muted">{t('A count of incidents someone filmed and CIR or a partner verified, not of all violence. Months without one are not shown and are not zero. ACLED events are excluded here; ACLED counts are in the conflict chart.')}</p>
    </Card>
  )
}

/** Comma-separated domain list from the coverage table, in the interface language. */
function domains(s: string): string {
  return s.split(',').map((d) => tr(d.trim())).join('، ')
}
