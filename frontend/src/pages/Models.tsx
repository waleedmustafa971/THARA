import { useCallback, useMemo, useState } from 'react'
import { base, catAxis, Chart, line, valueAxis } from '../components/Chart'
import { Card, DataTable, ErrorBox, Loading, Notice, RegistryNote, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtDate, fmtInt, fmtNum } from '../lib/format'
import { L, tr, tx, useLang } from '../lib/i18n'
import type { Tokens } from '../lib/theme'

const STATUS_NOTE: Record<string, string> = {
  primary: 'used for published outputs',
  baseline: 'reference baseline',
  benchmark: 'external benchmark',
  candidate: 'evaluated, not selected',
  analysis: 'analytical model',
}

function Evaluation({ id }: { id: string }) {
  const { t } = useLang()
  const e = useApi<J>(`/api/v1/models/${id}/evaluation`)
  const metrics: J[] = e.data?.metrics ?? []
  const morans: J[] = e.data?.morans_i ?? []
  const quantities = [...new Set(morans.map((m) => m.quantity))]
  const rounds = [...new Set(morans.map((m) => m.round))].sort()
  const moranOpt = useCallback((t: Tokens) => base(t, {
    xAxis: catAxis(t, rounds), yAxis: valueAxis(t, { name: tr("Moran's I") }),
    series: quantities.map((q, i) => line(tx(q.replace(/_/g, ' ')), rounds.map((r) => morans.find((m) => m.round === r && m.quantity === q)?.I ?? null), t.series[i], { showSymbol: true })),
  }), [morans]) // eslint-disable-line react-hooks/exhaustive-deps
  if (e.error) return <ErrorBox error={e.error} />
  if (!e.data) return <Loading what="evaluation" />
  const m = e.data.model
  return (
    <div className="grid" style={{ gap: 12 }}>
      <Card title={tx(m.name)} sub={`${m.model_id} · v${m.version} · ${tx(m.status)} (${STATUS_NOTE[m.status] ? t(STATUS_NOTE[m.status]) : ''}) · ${tx(m.research_grade)}`}>
        <dl className="kv">
          <dt>{t('Target')}</dt><dd dir="auto">{m.target}</dd>
          <dt>{t('Horizon')}</dt><dd dir="auto">{m.horizon}</dd>
          <dt>{t('Training period')}</dt><dd>{m.training_period} · n = {fmtInt(m.n_train)}</dd>
          <dt>{t('Validation')}</dt><dd dir="auto">{m.validation_strategy}</dd>
          <dt>{t('Trained')}</dt><dd>{t('{d} · code {c} · features v{f} · seed {s}', { d: fmtDate(m.trained_at), c: String(m.code_revision ?? '').slice(0, 8), f: m.feature_version, s: m.seed })}</dd>
          <dt>{t('Features')}</dt><dd className="small" dir="ltr">{Array.isArray(m.features) ? m.features.join(', ') : String(m.features ?? '—')}</dd>
          <dt>{t('Notes')}</dt><dd className="small" dir="auto">{m.notes}</dd>
        </dl>
        <RegistryNote />
        <details style={{ marginTop: 8 }}><summary className="small">{t('Hyperparameters & data snapshot')}</summary>
          <pre className="small" style={{ whiteSpace: 'pre-wrap' }}>{JSON.stringify(m.hyperparameters, null, 2)}{'\n'}{m.dataset_snapshot}</pre>
        </details>
      </Card>
      {metrics.length > 0 && (
        <Card title={t('Metrics (pooled across folds, weighted by n)')}>
          <DataTable rows={metrics} maxHeight={320} pageSize={100} cols={[
            { key: 'split_strategy', label: t('Split') }, { key: 'segment', label: t('Segment') }, { key: 'metric', label: t('Metric') },
            { key: 'value', label: t('Value'), num: true, render: (r: J) => fmtNum(r.value, 4) },
          ]} />
        </Card>
      )}
      {(e.data.metrics_by_fold ?? []).length > 0 && (
        <Card title={t('Metrics by fold')}>
          <DataTable rows={e.data.metrics_by_fold} maxHeight={300} pageSize={100} search={(r) => `${r.fold} ${r.metric} ${r.segment}`} cols={[
            { key: 'split_strategy', label: t('Split') }, { key: 'fold', label: t('Fold') }, { key: 'segment', label: t('Segment') },
            { key: 'metric', label: t('Metric') }, { key: 'value', label: t('Value'), num: true, render: (r: J) => fmtNum(r.value, 4) },
            { key: 'n', label: 'n', num: true },
          ]} />
        </Card>
      )}
      {morans.length > 0 && (
        <Card title={t('Spatial autocorrelation by IPC round')} sub={t('rook adjacency, 999 permutations')}>
          <Chart option={moranOpt} ariaLabel={t("Moran's I by round")}
            table={{ columns: [t('Round'), t('Quantity'), t("Moran's I"), 'p'], rows: morans.map((r) => [r.round, tx(r.quantity.replace(/_/g, ' ')), fmtNum(r.I, 3), fmtNum(r.p_value, 3)]) }} />
          <p className="small muted">{t('Positive I: neighbouring localities are more similar than chance. Residual autocorrelation means the model leaves spatially clustered errors — a reason to keep spatial terms and to report uncertainty at area level.')}</p>
        </Card>
      )}
      {(e.data.coefficients ?? []).length > 0 && (
        <Card title={t('Coefficients')}>
          <DataTable rows={e.data.coefficients} maxHeight={300} cols={Object.keys(e.data.coefficients[0]).map((k) => ({
            key: k, label: k, num: typeof e.data.coefficients[0][k] === 'number',
            render: (r: J) => (typeof r[k] === 'number' ? fmtNum(r[k], 4) : String(r[k] ?? '—')),
          }))} />
        </Card>
      )}
      {(e.data.confusion ?? []).length > 0 && (
        <Card title={t('Ordinal confusion (observed × predicted phase)')}>
          <DataTable rows={e.data.confusion} maxHeight={260} cols={Object.keys(e.data.confusion[0]).map((k) => ({ key: k, label: k, num: k !== 'observed' }))} />
        </Card>
      )}
    </div>
  )
}

export default function Models() {
  const { t } = useLang()
  const ms = useApi<J[]>('/api/v1/models')
  const cmp = useApi<J[]>('/api/v1/models/comparison/food-security')
  const feats = useApi<J[]>('/api/v1/features')
  const [sel, setSel] = useState<string | null>(null)
  const [split, setSplit] = useState<'rolling_origin' | 'leave_one_state_out'>('rolling_origin')
  // the IPC-projection benchmark covers only a subset of locality-rounds: shown separately on that subset
  const rows = useMemo(() => (cmp.data ?? []).filter((r: J) => r.split_strategy === split && r.model !== 'benchmark_ipc_projection')
    .sort((a: J, b: J) => a.mae - b.mae), [cmp.data, split])
  const subset = useMemo(() => (cmp.data ?? []).filter((r: J) => r.model === 'benchmark_ipc_projection' || r.split_strategy === 'rolling_origin_ipc_projection_subset')
    .sort((a: J, b: J) => a.mae - b.mae), [cmp.data])
  const persist = rows.find((r: J) => r.model === 'baseline_persistence')?.mae
  const barOpt = useCallback((t: Tokens) => base(t, {
    grid: { left: 8, right: 40, top: 10, bottom: 24, containLabel: true },
    xAxis: valueAxis(t, { name: tr('MAE, Phase 3+ share'), nameLocation: 'middle', nameGap: 22 }),
    yAxis: catAxis(t, rows.map((r: J) => tx(r.model.replace(/_/g, ' '))), { inverse: true }),
    tooltip: { trigger: 'item', backgroundColor: t.surface, borderColor: t.grid, textStyle: { color: t.ink }, formatter: (p: J) => `${p.name}: MAE ${fmtNum(p.value, 4)}` },
    legend: { show: false },
    series: [{
      type: 'bar', barWidth: 14, data: rows.map((r: J) => ({ value: r.mae, itemStyle: { color: r.model === 'baseline_persistence' ? t.ink2 : t.series[0], borderRadius: [0, 4, 4, 0] } })),
      label: { show: true, position: 'right', color: t.ink, formatter: (p: J) => fmtNum(p.value, 3) },
      markLine: persist ? { silent: true, symbol: 'none', lineStyle: { color: t.ink2, type: 'dashed' }, label: { show: false }, data: [{ xAxis: persist }] } : undefined,
    }],
  }), [rows, persist])

  if (ms.error) return <ErrorBox error={ms.error} />
  return (
    <div>
      <div className="page-head">
        <h1>{t('Predictive models')}</h1>
        <p><L en={<>All models, their status and complete validation record. A model is promoted to <b>primary</b> only if it beats its
          baseline out-of-sample; models that do not are shown here, not hidden.</>}
          ar={<>جميع النماذج وحالتها وسجلّ التحقق الكامل لكلٍّ منها. لا يُرقّى نموذج إلى <b>أساسي</b> إلا إذا تفوّق على خط الأساس الخاص به
          خارج العيّنة؛ والنماذج التي لا تتفوّق تُعرض هنا ولا تُخفى.</>} /></p>
      </div>
      <div className="grid g2" style={{ marginBottom: 16 }}>
        <Card title={t('Model A: Phase 3+ share forecast accuracy')} right={<Segmented label={t('Validation split')} value={split} onChange={setSplit}
          options={[{ value: 'rolling_origin', label: t('Rolling origin') }, { value: 'leave_one_state_out', label: t('Leave one state out') }]} />}>
          {rows.length ? <Chart option={barOpt} height={rows.length * 30 + 50} ariaLabel={t('Model MAE comparison')}
            table={{ columns: [t('Model'), 'MAE', 'RMSE', t('Bias'), 'FNR', 'n'], rows: rows.map((r: J) => [tx(r.model.replace(/_/g, ' ')), fmtNum(r.mae, 4), fmtNum(r.rmse, 4), fmtNum(r.bias, 4), fmtNum(r.cls_false_negative_rate, 3), r.n]) }} /> : <Loading />}
        </Card>
        <Card title={t('Reading these results')}>
          <Notice kind="warn"><L en={<>On the <b>rolling-origin</b> split (train on earlier IPC rounds, predict the next), no covariate model beats
            persistence: the best predictor of the next round is the last one. The <b>leave-one-state-out</b> split (spatial
            transfer within the same rounds) favours the covariate models, but it allows information from the same time period, so it is
            not used for model selection.</>}
            ar={<>في تقسيم <b>الأصل المتحرك</b> (التدريب على جولات سابقة والتنبؤ بالجولة التالية) لا يتفوّق أي نموذج بمتغيرات مفسِّرة على
            افتراض الاستمرار: أفضل متنبئ بالجولة التالية هو الجولة الأخيرة. أما تقسيم <b>استبعاد ولاية واحدة</b> (النقل المكاني ضمن الجولات نفسها)
            فيميل لصالح النماذج ذات المتغيرات، لكنه يسمح بمعلومات من الفترة الزمنية نفسها، لذا لا يُستخدم لاختيار النموذج.</>} /></Notice>
          {subset.length > 0 && (
            <>
              <h3>{t('Against the official IPC projection')}</h3>
              <p className="small muted">{t('Same {n} locality-rounds where an IPC projection covered the target period (one fold).', { n: subset[0]?.n })}</p>
              <table className="data" style={{ marginBottom: 10 }}>
                <thead><tr><th>{t('Forecast')}</th><th className="num">MAE</th><th className="num">{t('Bias')}</th></tr></thead>
                <tbody>{subset.map((r: J) => (
                  <tr key={r.model}><td>{r.model === 'benchmark_ipc_projection' ? t('Official IPC projection') : tx(r.model.replace(/_/g, ' '))}</td>
                    <td className="num">{fmtNum(r.mae, 3)}</td><td className="num">{fmtNum(r.bias, 3)}</td></tr>))}</tbody>
              </table>
            </>
          )}
          <p className="small">{t('With only six IPC rounds since 2021, and the April 2023 war shock in the middle, there is very little temporal signal to learn from. THARA therefore uses persistence for point forecasts and the Bayesian model (B) for probabilistic risk, where it is well calibrated and has a low false-negative rate.')}</p>
        </Card>
      </div>
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1fr) minmax(0, 1.2fr)' : '1fr' }}>
        <Card title={t('All models')} sub={t('click to inspect')}>
          {!ms.data ? <Loading /> : (
            <DataTable rows={ms.data} rowKey={(r) => r.model_id} selectedKey={sel} onRowClick={(r) => setSel(r.model_id)} maxHeight={640} pageSize={100} cols={[
              { key: 'model_id', label: t('Model'), render: (r: J) => <span dir="ltr">{r.model_id}</span> },
              { key: 'family', label: t('Family'), render: (r: J) => tx(r.family) },
              { key: 'status', label: t('Status'), render: (r: J) => <span title={STATUS_NOTE[r.status] ? t(STATUS_NOTE[r.status]) : undefined}>{r.status === 'primary' ? '★ ' : ''}{tx(r.status)}</span> },
              { key: 'research_grade', label: t('Grade'), render: (r: J) => tx(r.research_grade) },
              { key: 'n_train', label: 'n', num: true, render: (r: J) => fmtInt(r.n_train) },
            ]} />
          )}
        </Card>
        {sel && <Evaluation id={sel} />}
      </div>
      <Card title={t('Feature registry')} sub={t('every model input, its definition, source and missing-data treatment')}>
        <DataTable rows={feats.data ?? []} loading={feats.loading} maxHeight={420} pageSize={100} search={(r) => `${r.name} ${r.definition} ${r.source}`} cols={[
          { key: 'name', label: t('Feature'), render: (r: J) => <span dir="ltr">{r.name}</span> }, { key: 'definition', label: t('Definition') }, { key: 'unit', label: t('Unit') },
          { key: 'source', label: t('Source') }, { key: 'missing_treatment', label: t('Missing data') },
        ]} />
        <RegistryNote />
      </Card>
    </div>
  )
}
