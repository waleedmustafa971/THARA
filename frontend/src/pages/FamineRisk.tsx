import { useCallback, useMemo, useState } from 'react'
import { base, Chart, intervalPlot, valueAxis } from '../components/Chart'
import { RegionPanel } from '../components/RegionPanel'
import { SudanMap } from '../components/SudanMap'
import { Card, DataTable, ErrorBox, Loading, NatureBadge, Notice, ObsStatus, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtNum, fmtPct, fmtProb } from '../lib/format'
import { useLayer } from '../lib/layers'
import { L, tr, tx, useLang } from '../lib/i18n'
import { useNames } from '../lib/names'
import { useScale } from '../lib/scales'
import type { Tokens } from '../lib/theme'

function intervalOption(rows: J[], t: Tokens) {
  return intervalPlot(rows.map((r) => ({
    label: tx(r.term), mid: r.mean, lo: r.q05, hi: r.q95,
    tip: `<b>${tx(r.term)}</b><br/>${tr('mean')} ${fmtNum(r.mean, 3)}<br/>${tr('90% CI')} ${fmtNum(r.q05, 3)} … ${fmtNum(r.q95, 3)}<br/>P(>0) ${fmtNum(r.p_positive, 2)}`,
  })), t, tr('effect on logit Phase 3+ share (per SD)'))
}

export default function FamineRisk() {
  const { t } = useLang()
  const { place, stateName } = useNames()
  const [target, setTarget] = useState<'p3' | 'p4'>('p3')
  const [sel, setSel] = useState<string | null>(null)
  const est = useApi<J>('/api/v1/famine-risk/estimates')
  const ev = useApi<J>('/api/v1/models/model_b_bayes_phase3plus/evaluation')
  const cmp = useApi<J[]>('/api/v1/models/comparison/food-security')
  const persistMae = (cmp.data ?? []).find((r: J) => r.model === 'baseline_persistence' && r.split_strategy === 'rolling_origin')?.mae
  const Ly = useLayer(target === 'p3' ? 'model_risk' : 'model_phase4')
  const scale = useScale(target === 'p3' ? 'model_risk' : 'model_phase4')
  const coefs: J[] = (est.data?.coefficients ?? []).filter((c: J) => !String(c.term).startsWith('drift'))
  const drift = (est.data?.coefficients ?? []).find((c: J) => String(c.term).startsWith('drift'))
  const coefOpt = useCallback((tk: Tokens) => intervalOption(coefs, tk), [coefs])

  const calib = useMemo(() => {
    const bins = new Map<number, { p: number; o: number; n: number }>()
    for (const r of ev.data?.calibration ?? []) {
      const b = bins.get(r.bin) ?? { p: 0, o: 0, n: 0 }
      b.p += r.p_mean * r.n; b.o += r.observed * r.n; b.n += r.n
      bins.set(r.bin, b)
    }
    return [...bins.entries()].sort((a, b) => a[0] - b[0]).map(([, b]) => ({ p: b.p / b.n, o: b.o / b.n, n: b.n }))
  }, [ev.data])
  const calOpt = useCallback((t: Tokens) => base(t, {
    grid: { left: 8, right: 16, top: 30, bottom: 30, containLabel: true },
    xAxis: valueAxis(t, { min: 0, max: 1, name: tr('predicted probability'), nameLocation: 'middle', nameGap: 24, splitLine: { show: false } }),
    yAxis: valueAxis(t, { min: 0, max: 1, name: tr('observed frequency') }),
    tooltip: { trigger: 'item', backgroundColor: t.surface, borderColor: t.grid, textStyle: { color: t.ink }, formatter: (p: J) => `${tr('predicted')} ${fmtNum(p.value[0])}<br/>${tr('observed')} ${fmtNum(p.value[1])}<br/>n = ${p.value[2]}` },
    series: [
      { name: tr('Perfect calibration'), type: 'line', data: [[0, 0], [1, 1]], lineStyle: { color: t.axis, type: 'dashed', width: 1 }, itemStyle: { color: t.axis }, symbol: 'none' },
      { name: tr('Model B (out-of-sample)'), type: 'line', data: calib.map((c) => [c.p, c.o, c.n]), symbolSize: 8, lineStyle: { width: 2, color: t.series[0] }, itemStyle: { color: t.series[0], borderColor: t.surface, borderWidth: 2 } },
    ],
  }), [calib])

  const metrics: Record<string, number> = {}
  for (const m of ev.data?.metrics ?? []) if (m.split_strategy === 'rolling_origin') metrics[m.metric] = m.value

  if (est.error) return <ErrorBox error={est.error} />
  const rows: J[] = est.data?.estimates ?? []
  const pKey = (r: J) => (target === 'p3' ? r.probabilities?.p_share_ge_20pct : r.phase4plus?.probabilities?.p_share_ge_20pct)
  return (
    <div>
      <div className="page-head">
        <h1>{t('Famine risk early warning')}</h1>
        <p>{t('Bayesian hierarchical model (Model B) estimating, for each locality, the probability that the share of people in IPC Phase 3+ (and Phase 4+) reaches the 20% area threshold three months ahead.')}</p>
      </div>
      <Notice kind="crit">
        <L en={<><b>THARA does not declare or classify famine.</b> Famine (IPC Phase 5 area classification) requires evidence on food
          consumption, acute malnutrition and mortality, analysed under IPC protocols and reviewed by the Famine Review Committee.
          THARA holds no current nutrition survey or any subnational mortality data: only a 2018 pre-war survey baseline and
          planning caseloads. These are model probabilities of crossing population-share thresholds
          that can help prioritise attention and analysis; they are <b>not IPC classifications</b>.</>}
          ar={<><b>لا يعلن THARA المجاعة ولا يصنّفها.</b> يتطلب تصنيف المجاعة (المرحلة 5 على مستوى المنطقة في التصنيف المرحلي المتكامل)
          أدلةً على استهلاك الغذاء وسوء التغذية الحاد والوفيات، تُحلَّل وفق بروتوكولات التصنيف المرحلي وتراجعها لجنة مراجعة المجاعة.
          لا يملك THARA مسوحًا حديثة للتغذية ولا أي بيانات عن الوفيات دون المستوى الوطني، بل خط أساس من مسح 2018 السابق للحرب
          وأعدادًا تخطيطية للحالات فقط. هذه احتمالات نموذجية لتجاوز عتبات نسب السكان، قد تساعد في ترتيب أولويات
          الاهتمام والتحليل، وهي <b>ليست تصنيفات للتصنيف المرحلي المتكامل</b>.</>} />
      </Notice>
      <div className="grid g4" style={{ marginBottom: 16 }}>
        <div className="card stat"><div className="label">{t('Out-of-sample threshold recall')}</div><div className="value">{fmtPct(metrics.thr_recall, 0)}</div><div className="note">{t('share of localities that crossed 20% and were flagged (p ≥ 0.5)')}</div></div>
        <div className="card stat"><div className="label">{t('False-negative rate')}</div><div className="value">{fmtPct(metrics.thr_false_negative_rate, 1)}</div><div className="note">{t('missed threshold crossings (the costliest error)')}</div></div>
        <div className="card stat"><div className="label">{t('Brier score')}</div><div className="value">{fmtNum(metrics.thr_brier, 3)}</div><div className="note">{t('ROC-AUC {auc} · prevalence {p}', { auc: fmtNum(metrics.thr_roc_auc, 2), p: fmtPct(metrics.thr_prevalence, 0) })}</div></div>
        <div className="card stat"><div className="label">{t('Point-estimate MAE')}</div><div className="value">{fmtNum(metrics.mae, 3)}</div><div className="note">{metrics.mae > persistMae ? t('worse than persistence ({m})', { m: fmtNum(persistMae, 3) }) : t('persistence: {m}', { m: fmtNum(persistMae, 3) })} — {t('use as a risk model, not a point forecaster')}</div></div>
      </div>
      <div className="controls">
        <Segmented label={t('Threshold')} value={target} onChange={setTarget}
          options={[{ value: 'p3', label: t('P(Phase 3+ share ≥ 20%)') }, { value: 'p4', label: t('P(Phase 4+ share ≥ 20%)') }]} />
        <NatureBadge nature="model_estimate" />
        <span className="small muted">{t('Target period from {d}', { d: Ly.data?.target_period ?? '…' })}</span>
      </div>
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1.35fr) minmax(360px, 1fr)' : 'minmax(0, 1.35fr) minmax(0, 1fr)' }}>
        <Card><SudanMap values={Ly.values} scale={scale} onSelect={setSel} selected={sel}
          note={t('Blue probability scale — deliberately not IPC phase colours.')} /></Card>
        {sel ? <RegionPanel geoId={sel} onClose={() => setSel(null)} /> : (
          <Card title={t('Localities by estimated risk')} sub={t('click a row for details')}>
            {!est.data ? <Loading /> : (
              <DataTable rows={rows} loading={est.loading} rowKey={(r) => r.geographic_id} onRowClick={(r) => setSel(r.geographic_id)} maxHeight={500}
                initialSort={{ key: 'prob', dir: -1 }} search={(r) => `${r.name_en} ${r.adm1_name} ${place(r.geographic_id, r.name_en)} ${stateName(r.adm1_name)}`} cols={[
                  { key: 'name_en', label: t('Locality'), render: (r: J) => <span>{place(r.geographic_id, r.name_en)} <span className="muted small">{stateName(r.adm1_name)}</span></span> },
                  { key: 'prob', label: target === 'p3' ? 'P(3+ ≥ 20%)' : 'P(4+ ≥ 20%)', num: true, sort: pKey, render: (r: J) => fmtProb(pKey(r)) },
                  { key: 'point', label: t('Share (90% CI)'), num: true,
                    sort: (r: J) => target === 'p3' ? r.point : r.phase4plus?.point,
                    render: (r: J) => { const x = target === 'p3' ? r : r.phase4plus; return `${fmtPct(x?.point, 0)} (${fmtPct(x?.lower, 0)}–${fmtPct(x?.upper, 0)})` } },
                  { key: 'obs', label: t('Inputs'), sort: (r: J) => r.data_completeness, render: (r: J) => <ObsStatus status={r.observation_status} /> },
                ]} />
            )}
          </Card>
        )}
      </div>

      <div className="grid g2" style={{ marginTop: 16 }}>
        <Card title={t('What drives the estimates')} sub={t('posterior mean and 90% credible interval (standardised covariates)')}>
          {coefs.length ? <Chart option={coefOpt} height={Math.max(220, coefs.length * 26 + 40)} ariaLabel={t('Model B coefficients')}
            table={{ columns: [t('Term'), t('Mean'), '5%', '95%', 'P(>0)'], rows: coefs.map((c) => [tx(c.term), fmtNum(c.mean, 3), fmtNum(c.q05, 3), fmtNum(c.q95, 3), fmtNum(c.p_positive, 2)]) }} /> : <Loading />}
          <p className="small muted">{t('Grey intervals cross zero: the data cannot distinguish that effect from none.')}
            {drift && <> {t('Average round-to-round shock (logit): {m} (90% CI {lo} … {hi}).', { m: fmtNum(drift.mean, 2), lo: fmtNum(drift.q05, 2), hi: fmtNum(drift.q95, 2) })}</>}
            {' '}{t('Missing-domain indicators (e.g. “missing_markets”) absorb systematic differences of unobserved localities.')}</p>
        </Card>
        <Card title={t('Calibration')} sub={t('pooled rolling-origin folds, P(Phase 3+ share ≥ 20%)')}>
          {calib.length ? <Chart option={calOpt} ariaLabel={t('Calibration curve')}
            table={{ columns: [t('Predicted'), t('Observed'), 'n'], rows: calib.map((c) => [fmtNum(c.p), fmtNum(c.o), c.n]) }} /> : <Loading />}
          <p className="small muted">{t('Most localities sit above the 20% threshold in recent rounds (high prevalence), so low-probability bins contain few cases.')}</p>
        </Card>
        <Card title={t('Prior sensitivity')} sub={t('do conclusions depend on prior choices?')}>
          <DataTable rows={est.data?.prior_sensitivity ?? []} loading={est.loading} maxHeight={260} cols={[
            { key: 'variant', label: t('Variant'), render: (r: J) => tx(r.variant) },
            { key: 'mean_predicted_share', label: t('Mean share'), num: true, render: (r: J) => fmtPct(r.mean_predicted_share, 1) },
            { key: 'mean_p_ge_20pct', label: t('Mean P(≥20%)'), num: true, render: (r: J) => fmtNum(r.mean_p_ge_20pct) },
            { key: 'n_localities_p_ge_20pct_over_0.8', label: t('n P>0.8'), num: true, render: (r: J) => fmtNum(r['n_localities_p_ge_20pct_over_0.8'], 0) },
            { key: 'mean_ci90_width', label: t('CI width'), num: true, render: (r: J) => fmtPct(r.mean_ci90_width, 0) },
          ]} />
        </Card>
        <Card title={t('Missing evidence and uncertainty')} sub={t('interval width where a domain is observed vs missing')}>
          <DataTable rows={est.data?.missing_evidence ?? []} loading={est.loading} maxHeight={260} cols={[
            { key: 'domain', label: t('Domain'), render: (r: J) => tx(r.domain) },
            { key: 'n_observed', label: t('Observed'), num: true }, { key: 'n_missing', label: t('Missing'), num: true },
            { key: 'mean_ci90_width_observed', label: t('CI width (obs.)'), num: true, render: (r: J) => fmtPct(r.mean_ci90_width_observed, 0) },
            { key: 'mean_ci90_width_missing', label: t('CI width (missing)'), num: true, render: (r: J) => fmtPct(r.mean_ci90_width_missing, 0) },
          ]} />
        </Card>
      </div>
    </div>
  )
}
