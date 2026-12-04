import { useState } from 'react'
import { Card, DataTable, ErrorBox, Loading, ObsStatus, RegistryNote, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { daysAgo, fmtDate, fmtInt } from '../lib/format'
import { tx, useLang } from '../lib/i18n'
import { useNames } from '../lib/names'

function Provenance({ id, onClose }: { id: string; onClose: () => void }) {
  const p = useApi<J>(`/api/v1/data-sources/${id}/provenance`)
  const { t } = useLang()
  return (
    <Card title={t('Provenance: {id}', { id })} right={<button onClick={onClose} aria-label={t('Close provenance')}>✕</button>}>
      {p.error && <ErrorBox error={p.error} />}
      {!p.data ? <Loading /> : (p.data.snapshots ?? []).slice().reverse().map((s: J) => (
        <div key={s.stamp} style={{ marginBottom: 12 }}>
          <div><b>{s.stamp}</b> · {t('status {s}', { s: tx(s.status) })} · {t('retrieved {d}', { d: fmtDate(s.retrieved_at) })} {s.remote_version ? <span className="muted small">· {t('remote version {v}', { v: String(s.remote_version).slice(0, 40) })}</span> : null}</div>
          <table className="data"><thead><tr><th>{t('File')}</th><th className="num">{t('Bytes')}</th><th>SHA-256</th><th>{t('Source')}</th></tr></thead>
            <tbody>{(s.files ?? []).map((f: J) => (
              <tr key={f.filename}><td>{f.filename}</td><td className="num">{fmtInt(f.bytes)}</td><td><code title={f.sha256}>{String(f.sha256 ?? '').slice(0, 16)}…</code></td>
                <td className="small" dir="ltr"><a href={f.url} target="_blank" rel="noreferrer">{String(f.url ?? '').replace(/^https?:\/\//, '').slice(0, 60)}</a></td></tr>
            ))}</tbody></table>
        </div>
      ))}
      <p className="small muted">{t('Raw snapshots are immutable; normalised observations reference the snapshot and file they came from.')}</p>
    </Card>
  )
}

export default function Observatory() {
  const { t } = useLang()
  const { place, stateName } = useNames()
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
        <h1>{t('Data observatory')}</h1>
        <p>{t('Every source THARA uses or can use, its licence, access requirements, update policy, retrieval history, data-quality checks and locality-level coverage. Sources requiring credentials have optional connectors that run only when credentials are set.')}</p>
      </div>
      <div className="grid g4" style={{ marginBottom: 16 }}>
        <div className="card stat"><div className="label">{t('Datasets registered')}</div><div className="value">{ds.length}</div><div className="note">{t('{e} enabled · {c} need credentials', { e: ds.filter((d) => d.enabled).length, c: ds.filter((d) => d.access === 'credentials').length })}</div></div>
        <div className="card stat"><div className="label">{t('Observations')}</div><div className="value">{fmtInt(ds.reduce((s, d) => s + (d.n_observations ?? 0), 0))}</div><div className="note">{t('unified observation table')}</div></div>
        <div className="card stat"><div className="label">{t('Retrieval overdue')}</div><div className="value">{Object.values(fresh).filter((f: J) => f.retrieval_overdue && f.enabled).length}</div><div className="note">{t('vs each dataset’s update policy')}</div></div>
        <div className="card stat"><div className="label">{t('Localities well observed')}</div><div className="value">{q.data?.coverage_summary?.well_observed ?? '…'} / 189</div><div className="note">{t('all key domains current')}</div></div>
      </div>
      <div className="controls">
        <Segmented label={t('Section')} value={tab} onChange={setTab} options={[
          { value: 'datasets', label: t('Datasets') }, { value: 'quality', label: t('Quality checks') }, { value: 'coverage', label: t('Locality coverage') },
          { value: 'runs', label: t('Ingestion runs') }, { value: 'audit', label: t('Audit log') }]} />
      </div>
      <div className="grid" style={{ gridTemplateColumns: prov ? 'minmax(0, 1.2fr) minmax(0, 1fr)' : '1fr' }}>
        <div>
          {tab === 'datasets' && (
            <Card title={t('Datasets')} sub={t('click a row for provenance (snapshots and checksums)')}>
              <DataTable rows={ds} loading={src.loading} rowKey={(r) => r.dataset_id} selectedKey={prov} onRowClick={(r) => setProv(r.dataset_id)} maxHeight={640} pageSize={100}
                search={(r) => `${r.dataset_id} ${r.name} ${r.source_id} ${r.tags}`} cols={[
                  { key: 'dataset_id', label: t('Dataset'), render: (r: J) => <span title={r.name}><b>{r.dataset_id}</b><div className="small muted" dir="auto">{r.name}</div></span> },
                  { key: 'access', label: t('Access'), render: (r: J) => <span>{tx(r.access)}{r.sensitive ? ` · ${t('sensitive')}` : ''}{!r.enabled ? <div className="small muted">{t('disabled')}</div> : null}</span> },
                  { key: 'license', label: t('Licence') },
                  { key: 'spatial_resolution', label: t('Resolution'), render: (r: J) => <span className="small">{tx(r.spatial_resolution)} · {tx(r.temporal_resolution)}</span> },
                  { key: 'last_retrieved_at', label: t('Retrieved'), render: (r: J) => <span>{daysAgo(r.last_retrieved_at)}{fresh[r.dataset_id]?.retrieval_overdue && r.enabled ? ` · ${t('overdue')}` : ''}</span> },
                  { key: 'observation_end', label: t('Coverage'), render: (r: J) => <span className="small" dir="ltr">{fmtDate(r.observation_start)} → {fmtDate(r.observation_end)}</span> },
                  { key: 'n_observations', label: t('Obs.'), num: true, render: (r: J) => fmtInt(r.n_observations) },
                  { key: 'limitations', label: t('Limitations'), render: (r: J) => <span className="small" dir="auto">{r.limitations}</span> },
                ]} />
              <RegistryNote />
            </Card>
          )}
          {tab === 'quality' && (
            <>
              <Card title={t('Quality checks')}>
                {!q.data ? <Loading /> : <DataTable rows={q.data.reports} maxHeight={480} pageSize={100} search={(r) => `${r.dataset_id} ${r.check_name} ${r.detail}`} cols={[
                  { key: 'dataset_id', label: t('Dataset') }, { key: 'check_name', label: t('Check') }, { key: 'status', label: t('Status'), render: (r: J) => tx(r.status) },
                  { key: 'detail', label: t('Detail'), render: (r: J) => <span className="small" dir="auto">{r.detail}</span> },
                  { key: 'n_affected', label: t('Affected'), num: true, render: (r: J) => fmtInt(r.n_affected) },
                ]} />}
              </Card>
              <Card title={t('Values missing in source')} sub={t('never imputed silently; never treated as zero')}>
                {q.data && <DataTable rows={q.data.missingness_by_indicator} maxHeight={300} cols={[
                  { key: 'dataset_id', label: t('Dataset') }, { key: 'indicator', label: t('Indicator') }, { key: 'missingness_status', label: t('Status'), render: (r: J) => tx(r.missingness_status) },
                  { key: 'n', label: 'n', num: true, render: (r: J) => fmtInt(r.n) },
                ]} />}
              </Card>
            </>
          )}
          {tab === 'coverage' && (
            <Card title={t('Locality coverage')} sub={t('latest data age per domain (months); thresholds: IPC 12, markets 3, rainfall/NDVI/conflict 2, displacement 4')}>
              {!q.data ? <Loading /> : <DataTable rows={q.data.locality_coverage} maxHeight={640} pageSize={200} initialSort={{ key: 'coverage_score', dir: 1 }}
                search={(r) => `${r.name_en} ${r.adm1_id} ${place(r.geo_id, r.name_en)}`} cols={[
                  { key: 'name_en', label: t('Locality'), render: (r: J) => place(r.geo_id, r.name_en) }, { key: 'adm1_id', label: t('State'), render: (r: J) => stateName(null, r.adm1_id) },
                  { key: 'observation_status', label: t('Status'), render: (r: J) => <ObsStatus status={r.observation_status} /> },
                  ...['ipc', 'markets', 'rainfall', 'vegetation', 'conflict', 'displacement'].map((d) => ({
                    key: `age_${d}_months`, label: tx(d), num: true, render: (r: J) => (r[`age_${d}_months`] == null ? <span className="muted">{t('none')}</span> : String(r[`age_${d}_months`])),
                  })),
                  { key: 'missing_domains', label: t('Missing / stale'), render: (r: J) => String(r.missing_domains ?? '').split(',').filter(Boolean).map((d) => tx(d.trim())).join('، ') },
                ]} />}
            </Card>
          )}
          {tab === 'runs' && (
            <Card title={t('Ingestion runs')}>
              <DataTable rows={src.data?.ingestion_runs ?? []} loading={src.loading} maxHeight={600} pageSize={100} cols={Object.keys((src.data?.ingestion_runs ?? [{}])[0] ?? {}).slice(0, 9).map((k) => ({
                key: k, label: k, render: (r: J) => <span className="small">{String(r[k] ?? '—').slice(0, 80)}</span>,
              }))} />
            </Card>
          )}
          {tab === 'audit' && (
            <Card title={t('Audit log')} sub={t('model registrations, scenario runs, optimisations, pipeline runs')}>
              <DataTable rows={audit.data ?? []} loading={audit.loading} maxHeight={600} pageSize={100} cols={[
                { key: 'ts', label: t('Time'), render: (r: J) => <span className="small">{String(r.ts).slice(0, 19)}</span> },
                { key: 'actor', label: t('Actor') }, { key: 'action', label: t('Action') }, { key: 'target', label: t('Object') },
                { key: 'detail', label: t('Detail'), render: (r: J) => <code className="small">{String(r.detail ?? '').slice(0, 160)}</code> },
              ]} />
            </Card>
          )}
        </div>
        {prov && <Provenance id={prov} onClose={() => setProv(null)} />}
      </div>
    </div>
  )
}
