import { useCallback, useMemo, useState } from 'react'
import { base, Chart, line, timeAxis, valueAxis } from '../components/Chart'
import { RegionPanel } from '../components/RegionPanel'
import { SudanMap } from '../components/SudanMap'
import { Card, DataTable, ErrorBox, Loading, NatureBadge, Notice, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtInt, fmtNum, fmtPct } from '../lib/format'
import { tr, tx, useLang } from '../lib/i18n'
import { useLayer } from '../lib/layers'
import { useNames } from '../lib/names'
import { useScale } from '../lib/scales'
import type { Tokens } from '../lib/theme'

const MAP_LAYERS: [string, string][] = [
  ['access_watch', 'Warning signals'],
  ['partners_change', 'Organisations reporting'],
  ['hospital_access', 'Hospital within 1 hour'],
]

const WATCH_ORDER: Record<string, number> = { high: 3, watch: 2, low: 1, 'insufficient evidence': 0 }

/** THARA questions 4 and 5: where health care and humanitarian access may be deteriorating. */
export default function HealthAccess() {
  const d = useApi<J>('/api/v1/health-access')
  const [layer, setLayer] = useState('access_watch')
  const [sel, setSel] = useState<string | null>(null)
  const Ly = useLayer(layer)
  const scale = useScale(layer)
  const { t, lang } = useLang()
  const { place } = useNames()
  const signals: J[] = d.data?.signals ?? []

  const inc = useMemo(() => {
    const m: Record<string, [string, number][]> = {}
    for (const r of d.data?.national_incidents ?? []) (m[r.indicator] ??= []).push([r.observation_date, r.value])
    return m
  }, [d.data])
  const incOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: tr('reported incidents per month') }),
    series: [
      line(tr('Attacks on health care'), inc.ii_health_care_attacks ?? [], t.series[0], { showSymbol: true, symbolSize: 5 }),
      line(tr('Incidents against aid workers'), inc.ii_aid_worker_incidents ?? [], t.series[1], { showSymbol: true, symbolSize: 5 }),
    ],
  }), [inc, lang]) // eslint-disable-line react-hooks/exhaustive-deps

  const pres: J[] = d.data?.presence ?? []
  const presOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: tr('localities') }),
    series: [
      line(tr('No organisation reporting'), pres.map((r) => [r.month, r.localities_without_partner]), t.series[0], { showSymbol: true }),
      line(tr('No health organisation reporting'), pres.map((r) => [r.month, r.localities_without_health_partner]), t.series[1], { showSymbol: true }),
    ],
  }), [pres, lang]) // eslint-disable-line react-hooks/exhaustive-deps

  const fund: J[] = (d.data?.funding ?? []).filter((r: J) => r.indicator === 'humanitarian_funding_coverage')
  const fundOpt = useCallback((t: Tokens) => base(t, {
    xAxis: { type: 'category', data: fund.map((r) => String(r.year)), axisLabel: { color: t.ink2 } },
    yAxis: valueAxis(t, { max: 1, axisLabel: { color: t.ink2, formatter: (v: number) => `${v * 100}%` } }),
    tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => fmtPct(v, 0) },
    series: [{ type: 'bar', name: tr('Share of appeal funded'), data: fund.map((r) => r.value), itemStyle: { color: t.series[0] } }],
    legend: { show: false },
  }), [fund, lang]) // eslint-disable-line react-hooks/exhaustive-deps

  if (d.error) return <ErrorBox error={d.error} />
  const locs: J[] = d.data?.localities ?? []
  const counts: Record<string, number> = {}
  for (const r of locs) counts[r.watch_level] = (counts[r.watch_level] ?? 0) + 1
  return (
    <div>
      <div className="page-head">
        <h1>{t('Health & humanitarian access')}</h1>
        <p>{t('Where health care and humanitarian access may be deteriorating: organisations reporting activity in each locality (OCHA 3W), reported attacks on health care and aid workers (Insecurity Insight), potential travel time to hospitals (HeiGIT) and appeal funding (OCHA FTS).')}</p>
      </div>
      <Notice kind="info">{t('These are warning signals, not forecasts. No public series measures health or humanitarian access directly, so there is nothing to validate a forecast against. Each signal is shown with its value and month, and thresholds were fixed in advance.')}</Notice>
      <div className="controls">
        <Segmented label={t('Map layer')} value={layer} onChange={setLayer}
          options={MAP_LAYERS.map(([value, label]) => ({ value, label: tr(label) }))} />
        {Ly.data?.month && <span className="small muted">{t('Month {m}', { m: Ly.data.month })}</span>}
      </div>
      {Ly.data?.note && <Notice kind="info">{tx(Ly.data.note)}</Notice>}
      <div className="grid" style={{ gridTemplateColumns: sel ? 'minmax(0, 1.35fr) minmax(360px, 1fr)' : 'minmax(0, 1.3fr) minmax(0, 1fr)' }}>
        <Card title={tx(Ly.data?.label ?? '')} right={<NatureBadge nature={Ly.data?.data_nature ?? 'derived'} />}>
          <SudanMap values={Ly.values} scale={scale} onSelect={setSel} selected={sel} short
            tooltip={(id) => {
              const r = locs.find((x) => x.geo_id === id)
              if (!r) return null
              return <div className="small muted">{t('{n} of {k} signals observed, {f} raised', { n: r.n_signals_observed, k: signals.length, f: r.n_flags })}</div>
            }} />
        </Card>
        {sel ? <RegionPanel geoId={sel} onClose={() => setSel(null)} /> : (
          <Card title={t('The five warning signals')} sub={t('Model I · descriptive, not predictive')}>
            <ol className="small" style={{ margin: 0, paddingInlineStart: 18 }}>
              {signals.map((s) => <li key={s.key}>{tx(s.label)}</li>)}
            </ol>
            <dl className="kv" style={{ marginTop: 10 }}>
              <dt>{t('High (3 or more signals)')}</dt><dd>{fmtInt(counts.high ?? 0)}</dd>
              <dt>{t('Watch (2 signals)')}</dt><dd>{fmtInt(counts.watch ?? 0)}</dd>
              <dt>{t('Low (0–1 signals)')}</dt><dd>{fmtInt(counts.low ?? 0)}</dd>
              <dt>{t('Insufficient evidence (under 3 signals observed)')}</dt><dd>{fmtInt(counts['insufficient evidence'] ?? 0)}</dd>
            </dl>
            {d.data?.validation && <p className="small muted">{t('Check against later IPC change: {v}', { v: d.data.validation })}</p>}
          </Card>
        )}
      </div>
      <div className="grid g2" style={{ marginTop: 16 }}>
        <Card title={t('Localities with no organisation reporting')} sub={t('OCHA 3W, monthly')}>
          {pres.length ? <Chart option={presOpt} className="chart short" ariaLabel={t('Localities with no organisation reporting')}
            table={{ columns: [t('Month'), t('No organisation'), t('No health organisation')], rows: pres.map((r) => [String(r.month).slice(0, 7), fmtInt(r.localities_without_partner), fmtInt(r.localities_without_health_partner)]) }} /> : <Loading />}
          <p className="small muted">{t('Of 189 localities. A locality appears here when no organisation reported activities there that month; late reports also count, and recent months are often revised.')}</p>
        </Card>
        <Card title={t('Reported attacks on health care and aid workers')} sub={t('Insecurity Insight, all Sudan, since 2022')}>
          {Object.keys(inc).length ? <Chart option={incOpt} className="chart short" ariaLabel={t('Reported attacks on health care and aid workers')}
            table={{ columns: [t('Indicator'), t('Month'), t('Incidents')], rows: (d.data?.national_incidents ?? []).map((r: J) => [tx(r.indicator), String(r.observation_date).slice(0, 7), fmtInt(r.value)]) }} /> : <Loading />}
          <p className="small muted">{t('Reported incidents only; the provider publishes state and month, not locations.')}</p>
        </Card>
      </div>
      <div className="grid g2" style={{ marginTop: 16 }}>
        <Card title={t('Share of the humanitarian appeal funded')} sub={t('OCHA Financial Tracking Service via HDX HAPI')}>
          {fund.length ? <Chart option={fundOpt} className="chart short" ariaLabel={t('Share of the humanitarian appeal funded')}
            table={{ columns: [t('Year'), t('Funded')], rows: fund.map((r) => [String(r.year), fmtPct(r.value, 0)]) }} /> : <p className="muted">{t('No funding series.')}</p>}
          <p className="small muted">{t('National only. Funding keeps arriving after the year ends, so the current year is incomplete.')}</p>
        </Card>
        <Card title={t('What this page cannot tell you')}>
          <p className="small">{t('Whether a hospital is open today, where convoys can pass, or where aid is being blocked. THARA deliberately stores no facility locations, routes or movement data. Fewer organisations reporting can mean withdrawal, lost access or late reporting; check with the 3W focal points before acting on it.')}</p>
        </Card>
      </div>
      <Card title={t('Localities: warning signals')} sub={t('click a row for the locality profile')}>
        {!d.data ? <Loading /> : (
          <DataTable rows={locs.map((r) => ({ ...r, _rank: WATCH_ORDER[r.watch_level] ?? -1 }))} rowKey={(r) => r.geo_id}
            onRowClick={(r) => setSel(r.geo_id)} selectedKey={sel} initialSort={{ key: '_rank', dir: -1 }}
            search={(r) => `${r.name_en} ${r.adm1_id} ${place(r.geo_id, r.name_en)}`} cols={[
              { key: 'name_en', label: t('Locality'), render: (r: J) => place(r.geo_id, r.name_en) },
              { key: '_rank', label: t('Level'), render: (r: J) => tx(r.watch_level) },
              { key: 'n_flags', label: t('Signals raised'), num: true },
              { key: 'n_signals_observed', label: t('Observed'), num: true },
              { key: 'partners_falling_value', label: t('Orgs change'), num: true, render: (r: J) => r.partners_falling_value == null ? '—' : fmtPct(Math.expm1(r.partners_falling_value), 0) },
              { key: 'no_health_partner_value', label: t('Health orgs (3-m max)'), num: true, render: (r: J) => r.no_health_partner_value == null ? '—' : fmtInt(r.no_health_partner_value) },
              { key: 'aid_workers_attacked_value', label: t('Aid incidents, state (6 m)'), num: true, render: (r: J) => r.aid_workers_attacked_value == null ? '—' : fmtInt(r.aid_workers_attacked_value) },
              { key: 'far_from_hospital_value', label: t('Hospital ≤ 1 h'), num: true, render: (r: J) => r.far_from_hospital_value == null ? '—' : fmtPct(r.far_from_hospital_value, 0) },
              { key: 'flags', label: t('Signals'), render: (r: J) => (r.flags ? String(r.flags).split(',').map((f: string) => tx(signals.find((s) => s.key === f)?.label ?? f)).join(' · ') : '—') },
            ]} />
        )}
      </Card>
      <p className="small muted">{tx(d.data?.source ?? '')} · {fmtNum(locs.length, 0)} {t('localities')}</p>
    </div>
  )
}
