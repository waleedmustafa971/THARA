import { useState } from 'react'
import { Card, DataTable, ErrorBox, Loading, ObsStatus, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { daysAgo, fmtDate, fmtInt } from '../lib/format'

function Provenance({ id, onClose }: { id: string; onClose: () => void }) {
  const p = useApi<J>(`/api/v1/data-sources/${id}/provenance`)
  return (
    <Card title={`Provenance: ${id}`} right={<button onClick={onClose} aria-label="Close provenance">✕</button>}>
      {p.error && <ErrorBox error={p.error} />}
      {!p.data ? <Loading /> : (p.data.snapshots ?? []).slice().reverse().map((s: J) => (
        <div key={s.stamp} style={{ marginBottom: 12 }}>
          <div><b>{s.stamp}</b> · status {s.status} · retrieved {fmtDate(s.retrieved_at)} {s.remote_version ? <span className="muted small">· remote version {String(s.remote_version).slice(0, 40)}</span> : null}</div>
          <table className="data"><thead><tr><th>File</th><th className="num">Bytes</th><th>SHA-256</th><th>Source</th></tr></thead>
            <tbody>{(s.files ?? []).map((f: J) => (
              <tr key={f.filename}><td>{f.filename}</td><td className="num">{fmtInt(f.bytes)}</td><td><code title={f.sha256}>{String(f.sha256 ?? '').slice(0, 16)}…</code></td>
                <td className="small"><a href={f.url} target="_blank" rel="noreferrer">{String(f.url ?? '').replace(/^https?:\/\//, '').slice(0, 60)}</a></td></tr>
            ))}</tbody></table>
        </div>
      ))}
      <p className="small muted">Raw snapshots are immutable; normalised observations reference the snapshot and file they came from.</p>
    </Card>
  )
}

export default function Observatory() {
  const src = useApi<J>('/api/v1/data-sources')
  const q = useApi<J>('/api/v1/data-quality')
  const audit = useApi<J[]>('/api/v1/audit-log?limit=200')
  const [tab, setTab] = useState<'datasets' | 'quality' | 'coverage' | 'runs' | 'audit'>('datasets')
  const [prov, setProv] = useState<string | null>(null)
  if (src.error) return <ErrorBox error={src.error} />
  const ds: J[] = src.data?.datasets ?? []
  const fresh: Record<string, J> = Object.fromEntries((q.data?.freshness ?? []).map((f: J) => [f.dataset_id, f]))
  return (
    <div>
      <div className="page-head">
        <h1>Data observatory</h1>
        <p>Every source THARA uses or can use, its licence, access requirements, update policy, retrieval history, data-quality checks
          and locality-level coverage. Sources requiring credentials have optional connectors that run only when credentials are set.</p>
      </div>
      <div className="grid g4" style={{ marginBottom: 16 }}>
        <div className="card stat"><div className="label">Datasets registered</div><div className="value">{ds.length}</div><div className="note">{ds.filter((d) => d.enabled).length} enabled · {ds.filter((d) => d.access === 'credentials').length} need credentials</div></div>
        <div className="card stat"><div className="label">Observations</div><div className="value">{fmtInt(ds.reduce((s, d) => s + (d.n_observations ?? 0), 0))}</div><div className="note">unified observation table</div></div>
        <div className="card stat"><div className="label">Retrieval overdue</div><div className="value">{Object.values(fresh).filter((f: J) => f.retrieval_overdue && f.enabled).length}</div><div className="note">vs each dataset’s update policy</div></div>
        <div className="card stat"><div className="label">Localities well observed</div><div className="value">{q.data?.coverage_summary?.well_observed ?? '…'} / 189</div><div className="note">all key domains current</div></div>
      </div>
      <div className="controls">
        <Segmented label="Section" value={tab} onChange={setTab} options={[
          { value: 'datasets', label: 'Datasets' }, { value: 'quality', label: 'Quality checks' }, { value: 'coverage', label: 'Locality coverage' },
          { value: 'runs', label: 'Ingestion runs' }, { value: 'audit', label: 'Audit log' }]} />
      </div>
      <div className="grid" style={{ gridTemplateColumns: prov ? 'minmax(0, 1.2fr) minmax(0, 1fr)' : '1fr' }}>
        <div>
          {tab === 'datasets' && (
            <Card title="Datasets" sub="click a row for provenance (snapshots and checksums)">
              <DataTable rows={ds} loading={src.loading} rowKey={(r) => r.dataset_id} selectedKey={prov} onRowClick={(r) => setProv(r.dataset_id)} maxHeight={640} pageSize={100}
                search={(r) => `${r.dataset_id} ${r.name} ${r.source_id} ${r.tags}`} cols={[
                  { key: 'dataset_id', label: 'Dataset', render: (r: J) => <span title={r.name}><b>{r.dataset_id}</b><div className="small muted">{r.name}</div></span> },
                  { key: 'access', label: 'Access', render: (r: J) => <span>{r.access}{r.sensitive ? ' · sensitive' : ''}{!r.enabled ? <div className="small muted">disabled</div> : null}</span> },
                  { key: 'license', label: 'Licence' },
                  { key: 'spatial_resolution', label: 'Resolution', render: (r: J) => <span className="small">{r.spatial_resolution} · {r.temporal_resolution}</span> },
                  { key: 'last_retrieved_at', label: 'Retrieved', render: (r: J) => <span>{daysAgo(r.last_retrieved_at)}{fresh[r.dataset_id]?.retrieval_overdue && r.enabled ? ' · overdue' : ''}</span> },
                  { key: 'observation_end', label: 'Coverage', render: (r: J) => <span className="small">{fmtDate(r.observation_start)} → {fmtDate(r.observation_end)}</span> },
                  { key: 'n_observations', label: 'Obs.', num: true, render: (r: J) => fmtInt(r.n_observations) },
                  { key: 'limitations', label: 'Limitations', render: (r: J) => <span className="small">{r.limitations}</span> },
                ]} />
            </Card>
          )}
          {tab === 'quality' && (
            <>
              <Card title="Quality checks">
                {!q.data ? <Loading /> : <DataTable rows={q.data.reports} maxHeight={480} pageSize={100} search={(r) => `${r.dataset_id} ${r.check_name} ${r.detail}`} cols={[
                  { key: 'dataset_id', label: 'Dataset' }, { key: 'check_name', label: 'Check' }, { key: 'status', label: 'Status' },
                  { key: 'detail', label: 'Detail', render: (r: J) => <span className="small">{r.detail}</span> },
                  { key: 'n_affected', label: 'Affected', num: true, render: (r: J) => fmtInt(r.n_affected) },
                ]} />}
              </Card>
              <Card title="Values missing in source" sub="never imputed silently; never treated as zero">
                {q.data && <DataTable rows={q.data.missingness_by_indicator} maxHeight={300} cols={[
                  { key: 'dataset_id', label: 'Dataset' }, { key: 'indicator', label: 'Indicator' }, { key: 'missingness_status', label: 'Status' },
                  { key: 'n', label: 'n', num: true, render: (r: J) => fmtInt(r.n) },
                ]} />}
              </Card>
            </>
          )}
          {tab === 'coverage' && (
            <Card title="Locality coverage" sub="latest data age per domain (months); thresholds: IPC 12, markets 3, rainfall/NDVI/conflict 2, displacement 4">
              {!q.data ? <Loading /> : <DataTable rows={q.data.locality_coverage} maxHeight={640} pageSize={200} initialSort={{ key: 'coverage_score', dir: 1 }}
                search={(r) => `${r.name_en} ${r.adm1_id}`} cols={[
                  { key: 'name_en', label: 'Locality' }, { key: 'adm1_id', label: 'State' },
                  { key: 'observation_status', label: 'Status', render: (r: J) => <ObsStatus status={r.observation_status} /> },
                  ...['ipc', 'markets', 'rainfall', 'vegetation', 'conflict', 'displacement'].map((d) => ({
                    key: `age_${d}_months`, label: d, num: true, render: (r: J) => (r[`age_${d}_months`] == null ? <span className="muted">none</span> : String(r[`age_${d}_months`])),
                  })),
                  { key: 'missing_domains', label: 'Missing / stale' },
                ]} />}
            </Card>
          )}
          {tab === 'runs' && (
            <Card title="Ingestion runs">
              <DataTable rows={src.data?.ingestion_runs ?? []} loading={src.loading} maxHeight={600} pageSize={100} cols={Object.keys((src.data?.ingestion_runs ?? [{}])[0] ?? {}).slice(0, 9).map((k) => ({
                key: k, label: k, render: (r: J) => <span className="small">{String(r[k] ?? '—').slice(0, 80)}</span>,
              }))} />
            </Card>
          )}
          {tab === 'audit' && (
            <Card title="Audit log" sub="model registrations, scenario runs, optimisations, pipeline runs">
              <DataTable rows={audit.data ?? []} loading={audit.loading} maxHeight={600} pageSize={100} cols={[
                { key: 'ts', label: 'Time', render: (r: J) => <span className="small">{String(r.ts).slice(0, 19)}</span> },
                { key: 'actor', label: 'Actor' }, { key: 'action', label: 'Action' }, { key: 'target', label: 'Object' },
                { key: 'detail', label: 'Detail', render: (r: J) => <code className="small">{String(r.detail ?? '').slice(0, 160)}</code> },
              ]} />
            </Card>
          )}
        </div>
        {prov && <Provenance id={prov} onClose={() => setProv(null)} />}
      </div>
    </div>
  )
}
