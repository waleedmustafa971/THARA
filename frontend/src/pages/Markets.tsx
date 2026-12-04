import { useCallback, useMemo, useState } from 'react'
import { base, Chart, line, timeAxis, valueAxis } from '../components/Chart'
import { Card, DataTable, ErrorBox, Loading, NatureBadge, Notice, Segmented } from '../components/ui'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import { fmtDate, fmtInt, fmtMonth, fmtNum, fmtPct } from '../lib/format'
import type { Tokens } from '../lib/theme'

const STAPLES = ['Sorghum', 'Millet', 'Wheat flour']

export default function Markets() {
  const [commodity, setCommodity] = useState('Sorghum')
  const [range, setRange] = useState<'5y' | '10y' | 'all'>('5y')
  const [logScale, setLogScale] = useState(true)
  const d = useApi<J>(`/api/v1/markets/prices?commodity=${encodeURIComponent(commodity)}`)
  const cmp = useApi<J[]>('/api/v1/models/comparison/prices')
  const since = useMemo(() => {
    if (range === 'all') return '0000'
    const y = new Date().getFullYear() - (range === '5y' ? 5 : 10)
    return `${y}`
  }, [range])
  const ind: J[] = (d.data?.national_indicators ?? []).filter((x: J) => x.month >= since)
  const fc: J[] = d.data?.forecast ?? []

  const priceOpt = useCallback((t: Tokens) => {
    const last = ind[ind.length - 1]
    const join = last ? [[last.month, last.price_sdg]] : []
    return base(t, {
      xAxis: timeAxis(t),
      yAxis: valueAxis(t, { type: logScale ? 'log' : 'value', name: 'SDG per kg (national median)', axisLabel: { color: t.ink2, formatter: (v: number) => fmtNum(v, 0) } }),
      tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => (v == null ? '—' : `${fmtNum(v, 0)} SDG/kg`) },
      series: [
        line('Observed (median across markets)', ind.map((x) => [x.month, x.price_sdg]), t.series[0]),
        line('Composition-adjusted index', ind.map((x) => [x.month, x.fe_index_sdg]), t.series[2]),
        // 80% interval band: transparent lower + stacked width
        { name: '80% interval (lower)', type: 'line', data: fc.map((f) => [f.month, f.lower80]), stack: 'band', lineStyle: { opacity: 0 }, symbol: 'none', tooltip: { show: false } },
        { name: 'Forecast 80% interval', type: 'line', data: fc.map((f) => [f.month, f.upper80 - f.lower80]), stack: 'band', lineStyle: { opacity: 0 }, symbol: 'none', areaStyle: { color: t.series[1], opacity: 0.18 }, tooltip: { show: false } },
        line(`Forecast (${fc[0]?.model ?? 'model'})`, [...join, ...fc.map((f) => [f.month, f.point_sdg_kg])], t.series[1], { lineStyle: { width: 2, type: 'dashed' } }),
      ],
      legend: { top: 0, left: 0, textStyle: { color: t.ink2 }, data: ['Observed (median across markets)', 'Composition-adjusted index', `Forecast (${fc[0]?.model ?? 'model'})`, 'Forecast 80% interval'] },
    })
  }, [ind, fc, logScale])

  const yoyOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { axisLabel: { color: t.ink2, formatter: (v: number) => `${Math.round(v * 100)}%` } }),
    tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => fmtPct(v, 0) },
    series: [line('Year-on-year change (SDG)', ind.map((x) => [x.month, x.yoy_inflation]), t.series[0]),
      line('Year-on-year change (USD)', ind.map((x) => [x.month, x.usd_yoy_change]), t.series[1]),
      line('Year-on-year, composition-adjusted (SDG)', ind.map((x) => [x.month, x.fe_index_yoy]), t.series[2])],
  }), [ind])

  const anomOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: 'z-score vs trailing 3-year distribution' }),
    legend: { show: false },
    series: [line('Price anomaly (z)', ind.map((x) => [x.month, x.price_anomaly_z]), t.series[0], {
      markLine: { silent: true, symbol: 'none', lineStyle: { color: t.axis, type: 'dashed' }, label: { color: t.ink2 }, data: [{ yAxis: 2 }, { yAxis: -2 }] } })],
  }), [ind])

  const rationOpt = useCallback((t: Tokens) => base(t, {
    xAxis: timeAxis(t), yAxis: valueAxis(t, { name: 'USD per person per month' }),
    legend: { show: false }, tooltip: { ...(base(t).tooltip as object), valueFormatter: (v: number) => `$${fmtNum(v, 2)}` },
    series: [line('Cereal ration cost (13.5 kg)', ind.map((x) => [x.month, x.ration_cost_usd]), t.series[0])],
  }), [ind])

  const backtest = (cmp.data ?? []).filter((r: J) => r.model_id === `model_e_price_${commodity.toLowerCase().replace(' ', '_')}`)
  const bt = useMemo(() => {
    const m: Record<string, J> = {}
    for (const r of backtest) { const k = r.segment.replace('model=', ''); (m[k] ??= { model: k })[r.metric] = r.value }
    return Object.values(m)
  }, [backtest])
  const naive = bt.find((r) => r.model === 'naive')

  if (d.error) return <ErrorBox error={d.error} />
  const last = ind[ind.length - 1]
  return (
    <div>
      <div className="page-head">
        <h1>Food markets</h1>
        <p>WFP-monitored retail prices for staple foods. National series are medians across reporting markets. The set of
          markets changes: markets in besieged areas go silent and new markets joined from 2023. A composition-adjusted
          index (market fixed effects) is shown alongside, and reporting gaps are listed below.</p>
      </div>
      <div className="controls">
        <Segmented label="Commodity" value={commodity} onChange={setCommodity} options={STAPLES.map((s) => ({ value: s, label: s }))} />
        <Segmented label="Range" value={range} onChange={setRange} options={[{ value: '5y', label: '5 years' }, { value: '10y', label: '10 years' }, { value: 'all', label: 'All' }]} />
        <label><input type="checkbox" checked={logScale} onChange={(e) => setLogScale(e.target.checked)} /> log scale</label>
        <NatureBadge nature="observed" /><NatureBadge nature="model_forecast" />
      </div>
      {!d.data ? <Loading /> : (
        <>
          <div className="grid g4" style={{ marginBottom: 16 }}>
            <div className="card stat"><div className="label">Latest national median ({fmtMonth(last?.month)})</div><div className="value">{fmtNum(last?.price_sdg, 0)} <span className="small">SDG/kg</span></div><div className="note">{fmtInt(last?.n_markets)} markets reporting</div></div>
            <div className="card stat"><div className="label">Year-on-year (SDG)</div><div className="value">{fmtPct(last?.yoy_inflation, 0)}</div><div className="note">Composition-adjusted: {fmtPct(last?.fe_index_yoy, 0)} · USD: {fmtPct(last?.usd_yoy_change, 0)}</div></div>
            <div className="card stat"><div className="label">Price anomaly</div><div className="value">{fmtNum(last?.price_anomaly_z, 1)} σ</div><div className="note">vs trailing 3-year de-trended distribution</div></div>
            <div className="card stat"><div className="label">Cereal ration cost (proxy)</div><div className="value">${fmtNum(last?.ration_cost_usd, 2)}</div><div className="note">13.5 kg/person/month, USD at WFP-reported rates</div></div>
          </div>
          <div className="grid g2">
            <Card title={`${commodity} retail price`} sub="observed and 6-month forecast" className="span2">
              <Chart option={priceOpt} className="chart tall" ariaLabel={`${commodity} price series`}
                table={{ columns: ['Month', 'SDG/kg', 'Markets', 'Forecast', 'Lower 80', 'Upper 80'], rows: [
                  ...ind.map((x) => [fmtDate(x.month), fmtNum(x.price_sdg, 1), x.n_markets, null, null, null]),
                  ...fc.map((f) => [fmtDate(f.month), null, null, fmtNum(f.point_sdg_kg, 0), fmtNum(f.lower80, 0), fmtNum(f.upper80, 0)])] }} />
              <p className="small muted">Forecast model selected by rolling-origin backtest and used only if it beats the naive random walk.
                Sudan’s prices are dominated by currency depreciation; intervals are wide and should be read as such.
                {fc[0]?.interval_method === 'conformal' && <> The 80% interval is <b>conformal</b>: empirical quantiles of this model’s past
                  out-of-sample errors at each horizon, because the model’s own intervals proved too narrow in backtesting.</>}</p>
              <p className="small muted">The composition-adjusted index is a regression of log price on market and month effects (from 2019);
                the month effects form the index, so markets joining or leaving the sample do not move it. Neither series is the
                “true” national price: both cover reporting markets only.</p>
            </Card>
            <Card title="Year-on-year price change"><Chart option={yoyOpt} ariaLabel="Year-on-year change"
              table={{ columns: ['Month', 'YoY SDG', 'YoY USD', 'YoY adjusted'], rows: ind.map((x) => [fmtDate(x.month), fmtPct(x.yoy_inflation, 0), fmtPct(x.usd_yoy_change, 0), fmtPct(x.fe_index_yoy, 0)]) }} /></Card>
            <Card title="Price anomaly"><Chart option={anomOpt} ariaLabel="Price anomaly z-score"
              table={{ columns: ['Month', 'z'], rows: ind.map((x) => [fmtDate(x.month), fmtNum(x.price_anomaly_z, 2)]) }} /></Card>
            <Card title="Ration cost — affordability proxy" sub="price-based only">
              <Chart option={rationOpt} ariaLabel="Ration cost in USD"
                table={{ columns: ['Month', 'USD'], rows: ind.map((x) => [fmtDate(x.month), fmtNum(x.ration_cost_usd, 2)]) }} />
              <Notice kind="info">{d.data.affordability_note}</Notice>
            </Card>
            <Card title="Forecast backtest" sub="rolling origin · 24 origins · horizons 1–6 · log scale">
              <table className="data">
                <thead><tr><th>Model</th><th className="num">RMSE (log)</th><th className="num">MAPE</th><th className="num">80% coverage</th><th>vs naive</th></tr></thead>
                <tbody>{bt.sort((a, b) => a.rmse_log - b.rmse_log).map((r) => (
                  <tr key={r.model}><td>{r.model.replace(/_/g, ' ')}{fc[0]?.model === r.model ? ' (used)' : ''}</td><td className="num">{fmtNum(r.rmse_log, 3)}</td>
                    <td className="num">{fmtNum(r.mape_pct, 1)}%</td><td className="num">{fmtPct(r.interval_coverage_80, 0)}</td>
                    <td>{r.model === 'naive' ? 'baseline' : r.rmse_log < naive?.rmse_log ? '✓ better' : '✕ not better'}</td></tr>
                ))}</tbody>
              </table>
              <p className="small muted" style={{ marginTop: 6 }}>Interval coverage below 80% means the intervals are too narrow in practice.</p>
            </Card>
          </div>
          <SelectionBias sel={d.data.selection_bias} gaps={d.data.reporting_gaps ?? []} commodity={commodity} />
          <Card title="Markets" sub={`${(d.data.markets ?? []).length} markets with ${commodity} retail prices`} >
            <DataTable rows={d.data.markets ?? []} initialSort={{ key: 'last_month', dir: -1 }} search={(r) => `${r.market} ${r.admin1}`} maxHeight={340} cols={[
              { key: 'market', label: 'Market' }, { key: 'admin1', label: 'State' },
              { key: 'last_month', label: 'Last price', render: (r: J) => fmtMonth(r.last_month) },
              { key: 'n', label: 'Observations', num: true },
            ]} />
          </Card>
        </>
      )}
    </div>
  )
}

function SelectionBias({ sel, gaps, commodity }: { sel: J | null; gaps: J[]; commodity: string }) {
  if (!sel) return null
  const ratio = sel.mean_log_conflict_ratio_gap_vs_reporting
  const ci = (v: string | null) => (v ? (JSON.parse(v) as number[]) : null)
  const cc = ci(sel.ci95_conflict), cr = ci(sel.ci95_reentry)
  const sig = (c: number[] | null) => (c ? c[0] > 0 || c[1] < 0 : false)
  return (
    <Card title="Reporting gaps and selection bias" sub={`${commodity} retail · since 2021`}>
      <div className="grid g3" style={{ marginBottom: 12 }}>
        <div className="stat"><div className="label">Reporting gaps</div><div className="value">{fmtInt(sel.n_gaps)}</div>
          <div className="note">{fmtInt(sel.n_markets_with_gaps)} markets · {fmtInt(sel.n_open_gaps)} still silent</div></div>
        <div className="stat"><div className="label">Local conflict during gaps</div>
          <div className="value">{ratio == null ? '—' : `${ratio >= 0 ? '+' : ''}${fmtPct(Math.expm1(ratio), 0)}`}</div>
          <div className="note">vs. the same market's reporting months · 95% CI {cc ? `${fmtPct(Math.expm1(cc[0]), 0)} to ${fmtPct(Math.expm1(cc[1]), 0)}` : '—'}
            {sig(cc) ? '' : ' (includes 0)'}</div></div>
        <div className="stat"><div className="label">Price jump at re-entry</div>
          <div className="value">{sel.mean_reentry_excess_log_change == null ? '—' : fmtPct(Math.expm1(sel.mean_reentry_excess_log_change), 0)}</div>
          <div className="note">beyond the adjusted index · 95% CI {cr ? `${fmtPct(Math.expm1(cr[0]), 0)} to ${fmtPct(Math.expm1(cr[1]), 0)}` : '—'}
            {sig(cr) ? '' : ' (includes 0: not distinguishable from no bias)'}</div></div>
      </div>
      <p className="small muted">Markets tend to stop reporting when local conflict is high, so national figures are drawn
        disproportionately from calmer periods and places. A positive re-entry jump would mean prices in silent markets rose
        faster than elsewhere while unobserved. Missing months are never filled in.</p>
      <DataTable rows={gaps} initialSort={{ key: 'months', dir: -1 }} search={(r) => `${r.market} ${r.admin1}`} maxHeight={300} cols={[
        { key: 'market', label: 'Market' }, { key: 'admin1', label: 'State' },
        { key: 'gap_start', label: 'Silent from', render: (r: J) => fmtMonth(r.gap_start) },
        { key: 'gap_end', label: 'to', render: (r: J) => (r.gap_end ? fmtMonth(r.gap_end) : 'still silent') },
        { key: 'months', label: 'Months', num: true },
        { key: 'conflict_rate_6m_during_gap', label: 'Conflict rate during gap', num: true, render: (r: J) => fmtNum(r.conflict_rate_6m_during_gap, 1) },
        { key: 'conflict_rate_6m_when_reporting', label: '… when reporting', num: true, render: (r: J) => fmtNum(r.conflict_rate_6m_when_reporting, 1) },
        { key: 'reentry_excess_log_change', label: 'Re-entry jump', num: true, render: (r: J) => (r.reentry_excess_log_change == null ? '—' : fmtPct(Math.expm1(r.reentry_excess_log_change), 0)) },
      ]} />
    </Card>
  )
}
