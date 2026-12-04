import { Link } from 'react-router-dom'
import { useEffect, useMemo, useState } from 'react'
import { Card, DataTable, ErrorBox, Loading, ModelDisclaimer, NatureBadge, Segmented } from '../components/ui'
import type { Col } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtDate, fmtInt, fmtNum, fmtPct } from '../lib/format'
import { analysisLabel, L, tx, useLang } from '../lib/i18n'
import { useNames } from '../lib/names'
import { IPC_COLORS } from '../lib/theme'

function PhaseChip({ phase }: { phase: unknown }) {
  const { t } = useLang()
  if (typeof phase !== 'number') return <span className="muted">—</span>
  return <span className="status"><span className="dot" style={{ background: IPC_COLORS[phase], border: '1px solid var(--border)' }} aria-hidden />{t('Phase {p}', { p: phase })}</span>
}

export default function FoodSecurity() {
  const { t } = useLang()
  const { place } = useNames()
  const analyses = useApi<J[]>('/api/v1/food-security/analyses')
  const [analysis, setAnalysis] = useState<string>('')
  const [validity, setValidity] = useState('current')
  const [level, setLevel] = useState<'adm2' | 'adm1' | 'ipc_area'>('adm2')
  useEffect(() => {
    if (!analysis && analyses.data?.length) setAnalysis(analyses.data[analyses.data.length - 1].analysis)
  }, [analyses.data, analysis])
  const obs = useApi<J>(analysis ? `/api/v1/food-security/observations?level=${level}&analysis=${encodeURIComponent(analysis)}&validity=${encodeURIComponent(validity)}&limit=10000` : null)
  const fc = useApi<J>('/api/v1/food-security/forecasts')
  const cmp = useApi<J[]>('/api/v1/models/comparison/food-security')

  const units = useMemo(() => {
    const m = new Map<string, J>()
    for (const r of obs.data?.items ?? []) {
      const k = `${r.geographic_name}|${r.geographic_id ?? ''}|${r.reporting_period_start}`
      const u = m.get(k) ?? { name: r.geographic_name, geo_id: r.geographic_id, ps: r.reporting_period_start, pe: r.reporting_period_end,
        nature: r.data_nature, area_type: r.area_type, adm1: r.adm1_id, match: r.geo_match_method }
      u[r.indicator] = (u[r.indicator] ?? 0) + (r.value ?? NaN)
      if (r.indicator === 'ipc_area_phase_official') u.confidence = r.confidence_level
      m.set(k, u)
    }
    // multi-part units: shares must be recomputed from populations, not summed
    for (const u of m.values()) {
      const tot = [1, 2, 3, 4, 5].reduce((s, p) => s + (u[`ipc_phase${p}_population`] ?? 0), 0)
      if (tot > 0) {
        u.p3plus = ((u.ipc_phase3_population ?? 0) + (u.ipc_phase4_population ?? 0) + (u.ipc_phase5_population ?? 0)) / tot
        u.p4plus = ((u.ipc_phase4_population ?? 0) + (u.ipc_phase5_population ?? 0)) / tot
        u.pop = tot
      }
    }
    return [...m.values()]
  }, [obs.data])

  const cols: Col<J>[] = [
    { key: 'name', label: t('Unit'), render: (r) => <span title={r.geo_id ?? r.area_type}>{place(r.geo_id, r.name)}{r.area_type ? <span className="muted small"> · {tx(r.area_type.replace(/_/g, ' '))}</span> : null}</span> },
    { key: 'pop', label: t('Population classified'), num: true, render: (r) => fmtInt(r.pop) },
    { key: 'p3plus', label: t('Phase 3+'), num: true, render: (r) => fmtPct(r.p3plus, 0) },
    { key: 'p4plus', label: t('Phase 4+'), num: true, render: (r) => fmtPct(r.p4plus, 0) },
    { key: 'ipc_phase5_population', label: t('Phase 5 people'), num: true, render: (r) => fmtInt(r.ipc_phase5_population) },
    { key: 'ipc_area_phase_official', label: t('Official area phase'), render: (r) => <PhaseChip phase={r.ipc_area_phase_official} /> },
    { key: 'confidence', label: t('Confidence'), render: (r) => tx(r.confidence) },
    { key: 'ipc_area_phase_derived', label: t('20%-rule phase (derived)'), render: (r) => <PhaseChip phase={r.ipc_area_phase_derived} />,
      title: t('Computed by THARA from published shares using the IPC 20% rule. Not official.') },
  ]

  const models = fc.data?.models ?? {}
  // The IPC-projection benchmark exists only where a projection covered the target period: it is compared
  // with THARA models on that same subset, never against full-sample metrics.
  const persist = (cmp.data ?? []).filter((r: J) => r.split_strategy === 'rolling_origin' && r.model !== 'benchmark_ipc_projection')
  const bench = (cmp.data ?? []).filter((r: J) => r.model === 'benchmark_ipc_projection' || r.split_strategy === 'rolling_origin_ipc_projection_subset')
    .sort((a: J, b: J) => a.mae - b.mae)
  const pMae = persist.find((r: J) => r.model === 'baseline_persistence')?.mae
  return (
    <div>
      <div className="page-head">
        <h1>{t('Food security')}</h1>
        <p>{t('Official IPC acute food insecurity analyses for Sudan (National IPC Technical Working Group, via HDX) at state, locality and IPC-area level, followed by THARA model estimates with their validation record.')}</p>
      </div>
      <Card title={t('IPC analyses')} right={<NatureBadge nature={validity === 'current' ? 'official_assessment' : 'official_projection'} />}>
        <div className="controls">
          <label>{t('Analysis')}
            <select value={analysis} onChange={(e) => setAnalysis(e.target.value)}>
              {[...new Set((analyses.data ?? []).map((a: J) => a.analysis))].map((a) => <option key={a as string} value={a as string}>{analysisLabel(a)}</option>)}
            </select>
          </label>
          <Segmented label={t('Validity')} value={validity} onChange={setValidity}
            options={[{ value: 'current', label: t('Current') }, { value: 'first projection', label: t('1st projection') }, { value: 'second projection', label: t('2nd projection') }, { value: 'projection', label: t('Projection') }]} />
          <Segmented label={t('Level')} value={level} onChange={setLevel}
            options={[{ value: 'adm2', label: t('Localities') }, { value: 'ipc_area', label: t('Other IPC areas') }, { value: 'adm1', label: t('States') }]} />
        </div>
        {obs.error && <ErrorBox error={obs.error} />}
        {obs.loading ? <Loading /> : (
          <>
            <DataTable rows={units} cols={cols} initialSort={{ key: 'p3plus', dir: -1 }} search={(r) => `${r.name} ${place(r.geo_id, r.name)}`} />
            <p className="small muted" style={{ marginTop: 6 }}>
              {units.length === 0 && t('No units for this combination (not every analysis has every projection).') + ' '}
              {t('"Other IPC areas" are units that are not a single COD locality: IDP/refugee population groups, urban sub-areas, multi-locality groups. Units published with zero classified population are not analysed and are excluded, not shown as 0%. The official area phase is available only for the latest analysis (IPC GeoJSON).')}
            </p>
          </>
        )}
      </Card>

      <h2 style={{ marginTop: 24 }}>{t('Model estimates (Model A)')}</h2>
      <ModelDisclaimer />
      <div className="grid g2">
        <Card title={t('Validation: Phase 3+ share, 3-month lead')} sub={t('rolling origin by IPC round')}>
          {cmp.loading ? <Loading /> : (
            <table className="data">
              <thead><tr><th>{t('Model')}</th><th className="num">MAE</th><th className="num">RMSE</th><th className="num">{t('Bias')}</th><th className="num">FNR (≥20%)</th><th>{t('vs persistence')}</th></tr></thead>
              <tbody>
                {persist.map((r: J) => (
                  <tr key={r.model}><td>{tx(r.model.replace(/_/g, ' '))}</td><td className="num">{fmtNum(r.mae, 3)}</td><td className="num">{fmtNum(r.rmse, 3)}</td>
                    <td className="num">{fmtNum(r.bias, 3)}</td><td className="num">{fmtNum(r.cls_false_negative_rate, 3)}</td>
                    <td>{r.model === 'baseline_persistence' ? t('baseline') : r.mae < pMae ? t('✓ better') : t('✕ not better')}</td></tr>
                ))}
                {bench.length > 0 && (
                  <tr><td colSpan={6} className="small" style={{ paddingTop: 12 }}><b>{t('Same-subset comparison:')}</b> {t('only the {n} locality-rounds where an official IPC projection covered the target period', { n: bench[0]?.n })}</td></tr>
                )}
                {bench.map((r: J) => (
                  <tr key={r.model + r.split_strategy}><td>{tx(r.model.replace(/_/g, ' '))}</td>
                    <td className="num">{fmtNum(r.mae, 3)}</td><td className="num">{fmtNum(r.rmse, 3)}</td><td className="num">{fmtNum(r.bias, 3)}</td><td className="num">—</td>
                    <td>{r.model === 'benchmark_ipc_projection' ? t('official IPC projection') : r.model === 'baseline_persistence' ? t('baseline (subset)') : ''}</td></tr>
                ))}
              </tbody>
            </table>
          )}
          <p className="small muted" style={{ marginTop: 8 }}><L en={<>No THARA regression model beats simple persistence out-of-sample, so persistence is the
            primary point forecast. The official IPC projection, where available, was more accurate than every THARA model.
            Details on the <Link to="/models">Predictive Models</Link> page.</>}
            ar={<>لا يتفوّق أي نموذج انحدار في THARA على افتراض الاستمرار البسيط خارج العيّنة، لذا يبقى الاستمرار هو التنبؤ النقطي الأساسي.
            وكان الإسقاط الرسمي للتصنيف المرحلي، حيثما توفّر، أدقّ من جميع نماذج THARA. التفاصيل في صفحة <Link to="/models">النماذج التنبؤية</Link>.</>} /></p>
        </Card>
        <Card title={t('Current model outputs')} sub={t('primary models only')}>
          {Object.entries(models).map(([id, m]: [string, J]) => {
            const ps = m.predictions ?? []
            const mean = ps.reduce((s: number, p: J) => s + (p.point ?? 0), 0) / Math.max(1, ps.length)
            return (
              <div key={id} style={{ marginBottom: 10 }}>
                <b>{tx(m.name)}</b> <span className="small muted">v{m.version}</span>
                <div className="small muted">{t('{n} localities · target {d} · mean point {m}', { n: ps.length, d: fmtDate(ps[0]?.target_period_start), m: id.includes('ordinal') ? fmtNum(mean) : fmtPct(mean, 0) })}</div>
              </div>
            )
          })}
        </Card>
      </div>
    </div>
  )
}
