import { useMemo, useState } from 'react'
import { RegionPanel } from '../components/RegionPanel'
import { SudanMap } from '../components/SudanMap'
import { Card, ErrorBox, MODEL_DISCLAIMER, NatureBadge, Notice } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { useLayer } from '../lib/layers'
import { scaleFor } from '../lib/scales'
import { useTheme } from '../lib/theme'

export default function MapPage() {
  const layers = useApi<J[]>('/api/v1/map/layers')
  const [layer, setLayer] = useState('ipc_official')
  const [sel, setSel] = useState<string | null>(null)
  const L = useLayer(layer)
  const { tokens } = useTheme()
  const scale = useMemo(() => scaleFor(layer, tokens), [layer, tokens])
  const meta = L.data
  const isModel = layer.startsWith('model')
  return (
    <div>
      <div className="page-head">
        <h1>Sudan map</h1>
        <p>Locality-level layers (189 localities, OCHA COD-AB). Hover for values, click a locality for its full profile.
          Hatched grey means <b>no data</b> — it never means zero or normal.</p>
      </div>
      <div className="controls">
        <label>Layer
          <select value={layer} onChange={(e) => setLayer(e.target.value)} aria-label="Map layer">
            {(layers.data ?? []).map((l: J) => <option key={l.id} value={l.id}>{l.label}</option>)}
          </select>
        </label>
        {meta && <NatureBadge nature={meta.data_nature === 'observed/derived' ? 'observed' : meta.data_nature} />}
        {meta?.analysis && <span className="small muted">IPC analysis {meta.analysis} · {meta.period}</span>}
        {meta?.month && <span className="small muted">Month {meta.month}{meta.resolution ? ` · ${meta.resolution}` : ''}</span>}
        {meta?.target_period && <span className="small muted">Target period from {meta.target_period}</span>}
        {meta?.round && <span className="small muted">IPC round {meta.round} · {meta.n_significant_p05} of {meta.n_tests} at p &lt; 0.05 · {meta.n_significant_fdr} after FDR</span>}
      </div>
      {isModel && <Notice kind="warn"><b>Model estimate — not an IPC classification.</b> {MODEL_DISCLAIMER} Model layers use a blue
        probability scale and never the IPC phase colours.</Notice>}
      {meta?.note && <Notice kind="info">{meta.note}</Notice>}
      {L.error && <ErrorBox error={L.error} />}
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1.35fr) minmax(360px, 1fr)' : '1fr' }}>
        <Card>
          <SudanMap values={L.values} scale={scale} onSelect={setSel} selected={sel}
            tooltip={(id) => {
              const r = L.rows[id]
              if (!r) return <div className="muted small">No value for this layer</div>
              return (
                <div className="small muted">
                  {r.resolution && <div>Resolution: {r.resolution}{r.unit_name ? ` (${r.unit_name})` : ''}</div>}
                  {r.observation_status && <div>Inputs: {String(r.observation_status).replace(/_/g, ' ')}</div>}
                  {r.lower != null && <div>Phase 3+ share interval: {(r.lower * 100).toFixed(0)}–{(r.upper * 100).toFixed(0)}%</div>}
                  {r.missing_domains && <div>Missing/stale: {r.missing_domains}</div>}
                  {r.p_value != null && <div>Permutation p = {r.p_value.toFixed(3)} · FDR q = {r.q_value_fdr?.toFixed(3) ?? '—'}
                    {r.significant_fdr ? ' (survives FDR)' : ' (not significant after FDR)'}</div>}
                </div>
              )
            }} />
        </Card>
        {sel && <RegionPanel geoId={sel} onClose={() => setSel(null)} />}
      </div>
    </div>
  )
}
