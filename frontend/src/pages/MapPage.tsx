import { useState } from 'react'
import { RegionPanel } from '../components/RegionPanel'
import { SudanMap } from '../components/SudanMap'
import { Card, ErrorBox, ModelDisclaimerText, NatureBadge, Notice } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { analysisLabel, L, ltr, tx, useLang } from '../lib/i18n'
import { useLayer } from '../lib/layers'
import { useScale } from '../lib/scales'

/** Layer notes from the API, written out in Arabic where the API sends English. */
function LayerNote({ meta }: { meta: J }) {
  const { lang } = useLang()
  if (!meta?.note) return null
  if (lang === 'ar' && meta.layer?.startsWith('lisa')) {
    const what = meta.layer === 'lisa_level' ? 'نسبة السكان في المرحلة 3 فأعلى وفق التصنيف الرسمي' : 'التغيّر في نسبة السكان في المرحلة 3 فأعلى منذ الجولة السابقة'
    return <Notice kind="info">مؤشر موران المحلي على {what} (جولة IPC {meta.round}). اللون = تجمّع عند قيمة احتمالية بالتبديل p &lt; 0.05:
      {' '}{meta.n_significant_p05} من أصل {meta.n_tests} محلية، في حين يُتوقع نحو {Math.round(meta.n_tests * 0.05)} بالصدفة وحدها.
      {' '}يبقى {meta.n_significant_fdr} منها دالًّا بعد تصحيح معدل الاكتشاف الكاذب. التجمّع وصف إحصائي للتشابه مع المحليات المجاورة، وليس تصنيفًا.</Notice>
  }
  return <Notice kind="info">{tx(meta.note)}</Notice>
}

export default function MapPage() {
  const layers = useApi<J[]>('/api/v1/map/layers')
  const { t } = useLang()
  const [layer, setLayer] = useState('ipc_official')
  const [sel, setSel] = useState<string | null>(null)
  const Ly = useLayer(layer)
  const scale = useScale(layer)
  const meta = Ly.data
  const isModel = layer.startsWith('model')
  return (
    <div>
      <div className="page-head">
        <h1>{t('Sudan map')}</h1>
        <p><L en={<>Locality-level layers (189 localities, OCHA COD-AB). Hover for values, click a locality for its full profile.
          Hatched grey means <b>no data</b> — it never means zero or normal.</>}
          ar={<>طبقات على مستوى المحليات (189 محلية، حدود OCHA COD-AB). مرّر المؤشر لرؤية القيم، وانقر على محلية لعرض ملفها الكامل.
          الرمادي المخطَّط يعني <b>لا توجد بيانات</b>، ولا يعني أبدًا صفرًا أو وضعًا طبيعيًا.</>} /></p>
      </div>
      <div className="controls">
        <label>{t('Layer')}
          <select value={layer} onChange={(e) => setLayer(e.target.value)} aria-label={t('Map layer')}>
            {(layers.data ?? []).map((l: J) => <option key={l.id} value={l.id}>{tx(l.label)}</option>)}
          </select>
        </label>
        {meta && <NatureBadge nature={meta.data_nature === 'observed/derived' ? 'observed' : meta.data_nature} />}
        {meta?.analysis && <span className="small muted">{t('IPC analysis {analysis}', { analysis: analysisLabel(meta.analysis) })} · {ltr(meta.period)}</span>}
        {meta?.period && !meta?.analysis && <span className="small muted">{t('Period {p}', { p: ltr(meta.period) })}</span>}
        {meta?.month && <span className="small muted">{t('Month {m}', { m: meta.month })}{meta.resolution ? ` · ${tx(meta.resolution)}` : ''}</span>}
        {meta?.target_period && <span className="small muted">{t('Target period from {d}', { d: meta.target_period })}</span>}
        {meta?.round && <span className="small muted">{t('IPC round {r} · {s} of {n} at p < 0.05 · {f} after FDR', { r: meta.round, s: meta.n_significant_p05, n: meta.n_tests, f: meta.n_significant_fdr })}</span>}
      </div>
      {isModel && <Notice kind="warn"><b>{t('Model estimate — not an IPC classification.')}</b> <ModelDisclaimerText /> {t('Model layers use a blue probability scale and never the IPC phase colours.')}</Notice>}
      {meta && <LayerNote meta={meta} />}
      {Ly.error && <ErrorBox error={Ly.error} />}
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1.35fr) minmax(360px, 1fr)' : '1fr' }}>
        <Card>
          <SudanMap values={Ly.values} scale={scale} onSelect={setSel} selected={sel}
            tooltip={(id) => {
              const r = Ly.rows[id]
              if (!r) return <div className="muted small">{t('No value for this layer')}</div>
              return (
                <div className="small muted">
                  {r.resolution && <div>{t('Resolution: {r}', { r: tx(r.resolution) })}{r.unit_name ? ` (${r.unit_name})` : ''}</div>}
                  {r.observation_status && <div>{t('Inputs: {s}', { s: tx(String(r.observation_status).replace(/_/g, ' ')) })}</div>}
                  {r.ci95_low != null && <div>{t('95% interval: {lo}–{hi}%', { lo: r.ci95_low.toFixed(1), hi: r.ci95_high.toFixed(1) })}{r.unit_name ? ` · ${t('surveyed as {n}', { n: r.unit_name })}` : ''}</div>}
                  {r.lower != null && <div>{t('Phase 3+ share interval: {lo}–{hi}%', { lo: (r.lower * 100).toFixed(0), hi: (r.upper * 100).toFixed(0) })}</div>}
                  {r.missing_domains && <div>{t('Missing/stale: {d}', { d: String(r.missing_domains).split(',').map((d: string) => tx(d.trim())).join('، ') })}</div>}
                  {r.p_value != null && <div>{t('Permutation p = {p} · FDR q = {q}', { p: r.p_value.toFixed(3), q: r.q_value_fdr?.toFixed(3) ?? '—' })}
                    {r.significant_fdr ? t(' (survives FDR)') : t(' (not significant after FDR)')}</div>}
                </div>
              )
            }} />
        </Card>
        {sel && <RegionPanel geoId={sel} onClose={() => setSel(null)} />}
      </div>
    </div>
  )
}
