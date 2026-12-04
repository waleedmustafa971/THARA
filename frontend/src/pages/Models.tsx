import { useCallback, useMemo, useState } from 'react'
import { base, catAxis, Chart, line, valueAxis } from '../components/Chart'
import { Card, DataTable, ErrorBox, Loading, Notice, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtDate, fmtInt, fmtNum } from '../lib/format'
import type { Tokens } from '../lib/theme'

const STATUS_NOTE: Record<string, string> = {
  primary: 'used for published outputs',
  baseline: 'reference baseline',
  benchmark: 'external benchmark',
  candidate: 'evaluated, not selected',
  analysis: 'analytical model',
}

function Evaluation({ id }: { id: string }) {
  const e = useApi<J>(`/api/v1/models/${id}/evaluation`)
  const metrics: J[] = e.data?.metrics ?? []
  const morans: J[] = e.data?.morans_i ?? []
  const quantities = [...new Set(morans.map((m) => m.quantity))]
  const rounds = [...new Set(morans.map((m) => m.round))].sort()
  const moranOpt = useCallback((t: Tokens) => base(t, {
    xAxis: catAxis(t, rounds), yAxis: valueAxis(t, { name: "Moran's I" }),
    series: quantities.map((q, i) => line(q.replace(/_/g, ' '), rounds.map((r) => morans.find((m) => m.round === r && m.quantity === q)?.I ?? null), t.series[i], { showSymbol: true })),
  }), [morans]) // eslint-disable-line react-hooks/exhaustive-deps
  if (e.error) return <ErrorBox error={e.error} />
  if (!e.data) return <Loading what="evaluation" />
  const m = e.data.model
  return (
    <div className="grid" style={{ gap: 12 }}>
      <Card title={m.name} sub={`${m.model_id} · v${m.version} · ${m.status} (${STATUS_NOTE[m.status] ?? ''}) · ${m.research_grade}`}>
        <dl className="kv">
          <dt>Target</dt><dd>{m.target}</dd>
          <dt>Horizon</dt><dd>{m.horizon}</dd>
          <dt>Training period</dt><dd>{m.training_period} · n = {fmtInt(m.n_train)}</dd>
          <dt>Validation</dt><dd>{m.validation_strategy}</dd>
          <dt>Trained</dt><dd>{fmtDate(m.trained_at)} · code {String(m.code_revision ?? '').slice(0, 8)} · features v{m.feature_version} · seed {m.seed}</dd>
          <dt>Features</dt><dd className="small">{Array.isArray(m.features) ? m.features.join(', ') : String(m.features ?? '—')}</dd>
          <dt>Notes</dt><dd className="small">{m.notes}</dd>
        </dl>
        <details style={{ marginTop: 8 }}><summary className="small">Hyperparameters &amp; data snapshot</summary>
          <pre className="small" style={{ whiteSpace: 'pre-wrap' }}>{JSON.stringify(m.hyperparameters, null, 2)}{'\n'}{m.dataset_snapshot}</pre>
        </details>
      </Card>
      {metrics.length > 0 && (
        <Card title="Metrics (pooled across folds, weighted by n)">
          <DataTable rows={metrics} maxHeight={320} pageSize={100} cols={[
            { key: 'split_strategy', label: 'Split' }, { key: 'segment', label: 'Segment' }, { key: 'metric', label: 'Metric' },
            { key: 'value', label: 'Value', num: true, render: (r: J) => fmtNum(r.value, 4) },
          ]} />
        </Card>
      )}
      {(e.data.metrics_by_fold ?? []).length > 0 && (
        <Card title="Metrics by fold">
          <DataTable rows={e.data.metrics_by_fold} maxHeight={300} pageSize={100} search={(r) => `${r.fold} ${r.metric} ${r.segment}`} cols={[
            { key: 'split_strategy', label: 'Split' }, { key: 'fold', label: 'Fold' }, { key: 'segment', label: 'Segment' },
            { key: 'metric', label: 'Metric' }, { key: 'value', label: 'Value', num: true, render: (r: J) => fmtNum(r.value, 4) },
            { key: 'n', label: 'n', num: true },
          ]} />
        </Card>
      )}
      {morans.length > 0 && (
        <Card title="Spatial autocorrelation by IPC round" sub="rook adjacency, 999 permutations">
          <Chart option={moranOpt} ariaLabel="Moran's I by round"
            table={{ columns: ['Round', 'Quantity', "Moran's I", 'p'], rows: morans.map((r) => [r.round, r.quantity, fmtNum(r.I, 3), fmtNum(r.p_value, 3)]) }} />
          <p className="small muted">Positive I: neighbouring localities are more similar than chance. Residual autocorrelation means the
            model leaves spatially clustered errors — a reason to keep spatial terms and to report uncertainty at area level.</p>
        </Card>
      )}
      {(e.data.coefficients ?? []).length > 0 && (
        <Card title="Coefficients">
          <DataTable rows={e.data.coefficients} maxHeight={300} cols={Object.keys(e.data.coefficients[0]).map((k) => ({
            key: k, label: k, num: typeof e.data.coefficients[0][k] === 'number',
            render: (r: J) => (typeof r[k] === 'number' ? fmtNum(r[k], 4) : String(r[k] ?? '—')),
          }))} />
        </Card>
      )}
      {(e.data.confusion ?? []).length > 0 && (
        <Card title="Ordinal confusion (observed × predicted phase)">
          <DataTable rows={e.data.confusion} maxHeight={260} cols={Object.keys(e.data.confusion[0]).map((k) => ({ key: k, label: k, num: k !== 'observed' }))} />
        </Card>
      )}
    </div>
  )
}

export default function Models() {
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
    xAxis: valueAxis(t, { name: 'MAE, Phase 3+ share', nameLocation: 'middle', nameGap: 22 }),
    yAxis: catAxis(t, rows.map((r: J) => r.model.replace(/_/g, ' ')), { inverse: true }),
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
        <h1>Predictive models</h1>
        <p>All models, their status and complete validation record. A model is promoted to <b>primary</b> only if it beats its
          baseline out-of-sample; models that do not are shown here, not hidden.</p>
      </div>
      <div className="grid g2" style={{ marginBottom: 16 }}>
        <Card title="Model A: Phase 3+ share forecast accuracy" right={<Segmented label="Validation split" value={split} onChange={setSplit}
          options={[{ value: 'rolling_origin', label: 'Rolling origin' }, { value: 'leave_one_state_out', label: 'Leave one state out' }]} />}>
          {rows.length ? <Chart option={barOpt} height={rows.length * 30 + 50} ariaLabel="Model MAE comparison"
            table={{ columns: ['Model', 'MAE', 'RMSE', 'Bias', 'FNR', 'n'], rows: rows.map((r: J) => [r.model, fmtNum(r.mae, 4), fmtNum(r.rmse, 4), fmtNum(r.bias, 4), fmtNum(r.cls_false_negative_rate, 3), r.n]) }} /> : <Loading />}
        </Card>
        <Card title="Reading these results">
          <Notice kind="warn">On the <b>rolling-origin</b> split (train on earlier IPC rounds, predict the next), no covariate model beats
            persistence: the best predictor of the next round is the last one. The <b>leave-one-state-out</b> split (spatial
            transfer within the same rounds) favours the covariate models, but it allows information from the same time period, so it is
            not used for model selection.</Notice>
          {subset.length > 0 && (
            <>
              <h3>Against the official IPC projection</h3>
              <p className="small muted">Same {subset[0]?.n} locality-rounds where an IPC projection covered the target period (one fold).</p>
              <table className="data" style={{ marginBottom: 10 }}>
                <thead><tr><th>Forecast</th><th className="num">MAE</th><th className="num">Bias</th></tr></thead>
                <tbody>{subset.map((r: J) => (
                  <tr key={r.model}><td>{r.model === 'benchmark_ipc_projection' ? 'Official IPC projection' : r.model.replace(/_/g, ' ')}</td>
                    <td className="num">{fmtNum(r.mae, 3)}</td><td className="num">{fmtNum(r.bias, 3)}</td></tr>))}</tbody>
              </table>
            </>
          )}
          <p className="small">With only six IPC rounds since 2021, and the April 2023 war shock in the middle, there is very little
            temporal signal to learn from. THARA therefore uses persistence for point forecasts and the Bayesian model (B) for
            probabilistic risk, where it is well calibrated and has a low false-negative rate.</p>
        </Card>
      </div>
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1fr) minmax(0, 1.2fr)' : '1fr' }}>
        <Card title="All models" sub="click to inspect">
          {!ms.data ? <Loading /> : (
            <DataTable rows={ms.data} rowKey={(r) => r.model_id} selectedKey={sel} onRowClick={(r) => setSel(r.model_id)} maxHeight={640} pageSize={100} cols={[
              { key: 'model_id', label: 'Model' },
              { key: 'family', label: 'Family' },
              { key: 'status', label: 'Status', render: (r: J) => <span title={STATUS_NOTE[r.status]}>{r.status === 'primary' ? '★ ' : ''}{r.status}</span> },
              { key: 'research_grade', label: 'Grade' },
              { key: 'n_train', label: 'n', num: true, render: (r: J) => fmtInt(r.n_train) },
            ]} />
          )}
        </Card>
        {sel && <Evaluation id={sel} />}
      </div>
      <Card title="Feature registry" sub="every model input, its definition, source and missing-data treatment">
        <DataTable rows={feats.data ?? []} loading={feats.loading} maxHeight={420} pageSize={100} search={(r) => `${r.name} ${r.definition} ${r.source}`} cols={[
          { key: 'name', label: 'Feature' }, { key: 'definition', label: 'Definition' }, { key: 'unit', label: 'Unit' },
          { key: 'source', label: 'Source' }, { key: 'missing_treatment', label: 'Missing data' },
        ]} />
      </Card>
    </div>
  )
}
