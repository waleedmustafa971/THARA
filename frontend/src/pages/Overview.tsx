import { useCallback } from 'react'
import { Link } from 'react-router-dom'
import { base, Chart, line, timeAxis, valueAxis } from '../components/Chart'
import { Card, DataTable, ErrorBox, Loading, ModelDisclaimerText, NatureBadge, Notice, OBS_STATUS, ObsStatus, RegistryNote, Stat } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { daysAgo, fmtDate, fmtInt, fmtNum, fmtPct, fmtPeople } from '../lib/format'
import { analysisLabel, L, ltr, tr, tx, useLang } from '../lib/i18n'
import type { Tokens } from '../lib/theme'

export default function Overview() {
  const o = useApi<J>('/api/v1/overview')
  const { t } = useLang()
  const hist: J[] = o.data?.ipc_history_phase3plus ?? []
  const histOpt = useCallback((tk: Tokens) => base(tk, {
    xAxis: timeAxis(tk), yAxis: valueAxis(tk, { axisLabel: { color: tk.ink2, formatter: (v: number) => fmtPeople(v) } }),
    tooltip: { ...(base(tk).tooltip as object), valueFormatter: (v: number) => fmtInt(v) },
    legend: { show: false },
    series: [line(tr('People in IPC Phase 3+ (current analyses)'), hist.map((h) => [h.ps, h.value]), tk.series[0], { showSymbol: true })],
  }), [hist])

  if (o.error) return <ErrorBox error={o.error} />
  if (!o.data) return <Loading what="overview" />
  const LI = o.data.latest_ipc
  const cur = LI.periods?.current ?? {}
  const projs = Object.entries(LI.periods ?? {}).filter(([k]) => k !== 'current') as [string, J][]
  const fc = (o.data.model_forecast_summary ?? [])[0]
  const cov = o.data.coverage ?? {}
  const ds: J[] = o.data.data_freshness ?? []
  const an = analysisLabel(LI.analysis)
  return (
    <div>
      <div className="page-head">
        <h1>{t('Sudan food security overview')}</h1>
        <p>{t('Latest official IPC figures, recent trends, model early-warning estimates and the state of the evidence base. Official classifications and THARA model estimates are always labelled separately.')}</p>
      </div>

      <div className="grid g4" style={{ marginBottom: 16 }}>
        <Stat label={t('People in IPC Phase 3+ (Crisis or worse)')} badge={<NatureBadge nature={cur.data_nature} />}
          value={fmtPeople(cur.ipc_phase3plus_population)}
          note={t('{share} of {pop} analysed · {period} · IPC {analysis}', { share: fmtPct(cur.ipc_phase3plus_share, 0), pop: fmtPeople(cur.ipc_population_analyzed), period: cur.period, analysis: an })} />
        <Stat label={t('People in IPC Phase 4 (Emergency)')} value={fmtPeople(cur.ipc_phase4_population)} note={t('Current period {period}', { period: cur.period })} />
        <Stat label={t('People in IPC Phase 5 (Catastrophe, household level)')} value={fmtInt(cur.ipc_phase5_population)}
          note={t('Household Phase 5 is distinct from an area Famine classification.')} />
        <Stat label={t('Localities with adequate current data')} value={`${cov.well_observed ?? 0} / 189`}
          note={Object.entries(cov).filter(([k]) => k !== 'well_observed').map(([k, v]) => `${v} ${OBS_STATUS[k] ? t(OBS_STATUS[k].label).toLowerCase() : k}`).join(' · ')} />
      </div>

      <div className="grid g2" style={{ marginBottom: 16 }}>
        <Card title={t('Official IPC projections')} sub={t('IPC analysis {analysis}', { analysis: an })} right={<NatureBadge nature="official_projection" />}>
          <table className="data">
            <thead><tr><th>{t('Projection')}</th><th>{t('Period')}</th><th className="num">{t('Population classified')}</th><th className="num">{t('Phase 3+')}</th><th className="num">{t('Share')}</th><th className="num">{t('Phase 4')}</th><th className="num">{t('Phase 5')}</th></tr></thead>
            <tbody>
              {projs.map(([k, p]) => (
                <tr key={k}><td>{tx(k)}</td><td>{ltr(p.period)}</td><td className="num">{fmtPeople(p.ipc_population_analyzed)}</td>
                  <td className="num">{fmtPeople(p.ipc_phase3plus_population)}</td><td className="num">{fmtPct(p.ipc_phase3plus_share, 0)}</td>
                  <td className="num">{fmtPeople(p.ipc_phase4_population)}</td><td className="num">{fmtInt(p.ipc_phase5_population)}</td></tr>
              ))}
            </tbody>
          </table>
          <p className="small muted" style={{ marginTop: 8 }}>
            <L en={<>Projections classified only part of the population (areas not projected are published with zeros; THARA treats
              them as <b>not analysed</b> and computes shares over the classified population). Projection totals are therefore
              not comparable to the current-period national total.</>}
              ar={<>لم تصنّف الإسقاطات إلا جزءًا من السكان (تُنشر المناطق غير المشمولة بالإسقاط بأصفار، ويعاملها THARA على أنها
              <b> غير محلَّلة</b> ويحسب النسب على السكان المصنَّفين فقط). لذلك لا تُقارَن مجاميع الإسقاطات بالمجموع الوطني للفترة الحالية.</>} />
          </p>
          <p className="small"><a href={LI.source_url} target="_blank" rel="noreferrer">{t('Source: {source}', { source: LI.source })}</a></p>
        </Card>
        <Card title={t('People in IPC Phase 3+ over time')} sub={t('Official current analyses (national)')} right={<NatureBadge nature="official_assessment" />}>
          <Chart option={histOpt} ariaLabel={t('People in IPC Phase 3+ by analysis')}
            table={{ columns: [t('Analysis'), t('Period start'), t('Phase 3+ people')], rows: hist.map((h) => [analysisLabel(h.analysis), fmtDate(h.ps), fmtInt(h.value)]) }} />
          <p className="small muted">{t('National coverage of IPC analyses varied between rounds; earlier rounds did not cover every locality.')}</p>
        </Card>
      </div>

      <div className="grid g3" style={{ marginBottom: 16 }}>
        <Card title={t('Model early warning')} right={<NatureBadge nature="model_estimate" />}>
          {fc ? (
            <>
              <L en={<p><b>{fmtInt(fc.n_high)}</b> of {fc.n} localities have a model probability &gt; 0.8 that ≥ 20% of the population is in
                Phase 3+ in the period starting <b>{fmtDate(fc.target_period_start)}</b> (issued {fmtDate(fc.issue_date)}).</p>}
                ar={<p>في <b>{fmtInt(fc.n_high)}</b> من أصل {fc.n} محلية، يقدّر النموذج باحتمال يزيد على 0.8 أن 20% أو أكثر من السكان
                  سيكونون في المرحلة 3 فأعلى خلال الفترة التي تبدأ في <b>{fmtDate(fc.target_period_start)}</b> (صدر في {fmtDate(fc.issue_date)}).</p>} />
              <p className="small muted">{t('Mean estimated Phase 3+ share {share}; mean input completeness {c}.', { share: fmtPct(fc.mean_point, 0), c: fmtPct(fc.completeness, 0) })}</p>
              <p className="small muted"><ModelDisclaimerText /></p>
              <Link to="/famine-risk">{t('Open risk estimates →')}</Link>
            </>
          ) : <p className="muted">{t('No model estimates available.')}</p>}
        </Card>
        <Card title={t('Critical data gaps')} className="span2">
          <DataTable rows={o.data.critical_gaps ?? []} maxHeight={260} pageSize={12} cols={[
            { key: 'dataset_id', label: t('Dataset') }, { key: 'check_name', label: t('Check') },
            { key: 'status', label: t('Status'), render: (r: J) => tx(r.status) }, { key: 'detail', label: t('Detail') },
            { key: 'n_affected', label: t('Affected'), num: true, render: (r: J) => fmtInt(r.n_affected) },
          ]} />
          <RegistryNote />
        </Card>
      </div>

      <Card title={t('Data freshness')} sub={t('Last retrieval and latest observation per dataset')}>
        <DataTable rows={ds} maxHeight={360} pageSize={40} initialSort={{ key: 'dataset_id', dir: 1 }} cols={[
          { key: 'dataset_id', label: t('Dataset'), render: (r: J) => <span title={r.name}>{r.dataset_id}</span> },
          { key: 'last_status', label: t('Status'), render: (r: J) => r.enabled ? tx(r.last_status ?? 'not run') : <span className="muted">{t('disabled ({access})', { access: tx(r.access) })}</span> },
          { key: 'last_retrieved_at', label: t('Retrieved'), render: (r: J) => daysAgo(r.last_retrieved_at) },
          { key: 'observation_end', label: t('Latest observation'), render: (r: J) => fmtDate(r.observation_end) },
          { key: 'update_policy_days', label: t('Update policy'), num: true, render: (r: J) => t('{n} d', { n: r.update_policy_days }) },
          { key: 'n_observations', label: t('Observations'), num: true, render: (r: J) => fmtInt(r.n_observations) },
        ]} />
      </Card>
      <p className="small muted" style={{ marginTop: 12 }}>{t('Coverage status legend:')} {Object.keys(OBS_STATUS).map((k) => <span key={k} style={{ marginInlineEnd: 12 }}><ObsStatus status={k} /></span>)} · {t('values {one} = all six domains current.', { one: fmtNum(1) })}</p>
      <Notice kind="info">{t('An absence of reported food insecurity is not evidence of food security. Where data are missing, THARA shows “no data” and widens uncertainty rather than assuming normal conditions.')}</Notice>
    </div>
  )
}
