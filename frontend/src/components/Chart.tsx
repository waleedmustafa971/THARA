import * as echarts from 'echarts'
import langAR from 'echarts/i18n/langAR-obj.js'
import { useEffect, useRef, useState } from 'react'
import { getLang, useLang } from '../lib/i18n'
import type { ReactNode } from 'react'
import { useTheme } from '../lib/theme'
import type { Tokens } from '../lib/theme'

type Opt = echarts.EChartsCoreOption

echarts.registerLocale('AR', langAR as unknown as Parameters<typeof echarts.registerLocale>[1])

/** Common chart chrome: recessive axes/grid, system font, text in ink tokens (never series colour). */
export function base(t: Tokens, extra: Partial<Record<string, unknown>> = {}): Opt {
  return {
    backgroundColor: 'transparent',
    textStyle: { fontFamily: getLang() === 'ar' ? 'Segoe UI, Tahoma, Noto Sans Arabic, sans-serif' : 'system-ui, -apple-system, Segoe UI, sans-serif', color: t.ink2, fontSize: 11 },
    color: t.series,
    grid: { left: 8, right: 16, top: 52, bottom: 8, containLabel: true },
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'line', lineStyle: { color: t.axis } },
      backgroundColor: t.surface, borderColor: t.grid, textStyle: { color: t.ink, fontSize: 12 },
      confine: true,
    },
    // legend starts on the reading side; plot axes keep time running left→right in both languages
    legend: { top: 0, ...(getLang() === 'ar' ? { right: 0 } : { left: 0 }), textStyle: { color: t.ink2 }, icon: 'roundRect', itemWidth: 12, itemHeight: 4 },
    ...extra,
  }
}

export function timeAxis(t: Tokens, extra: Record<string, unknown> = {}) {
  return {
    type: 'time', axisLine: { lineStyle: { color: t.axis } }, axisTick: { show: false },
    axisLabel: { color: t.ink2, hideOverlap: true }, splitLine: { show: false }, ...extra,
  }
}

export function valueAxis(t: Tokens, extra: Record<string, unknown> = {}) {
  return {
    type: 'value', axisLine: { show: false }, axisTick: { show: false },
    axisLabel: { color: t.ink2 }, splitLine: { lineStyle: { color: t.grid } },
    nameTextStyle: { color: t.ink2, align: 'left' }, ...extra,
  }
}

export function catAxis(t: Tokens, data: string[], extra: Record<string, unknown> = {}) {
  return {
    type: 'category', data, axisLine: { lineStyle: { color: t.axis } }, axisTick: { show: false },
    axisLabel: { color: t.ink2, hideOverlap: true }, ...extra,
  }
}

/** 2px line series with ≥8px hover markers. */
export function line(name: string, data: unknown[], color?: string, extra: Record<string, unknown> = {}) {
  return {
    name, type: 'line', data, showSymbol: false, symbolSize: 8, connectNulls: false,
    lineStyle: { width: 2, ...(color ? { color } : {}) }, ...(color ? { itemStyle: { color } } : {}),
    emphasis: { focus: 'series' }, ...extra,
  }
}

export interface IntervalRow { label: string; mid: number; lo: number; hi: number; tip?: string }

/** Horizontal point + interval plot. Intervals crossing zero are drawn in secondary ink (not distinguishable from 0). */
export function intervalPlot(rows: IntervalRow[], t: Tokens, xName: string): Opt {
  return base(t, {
    grid: { left: 8, right: 24, top: 10, bottom: 30, containLabel: true },
    tooltip: {
      trigger: 'item', backgroundColor: t.surface, borderColor: t.grid, textStyle: { color: t.ink, fontSize: 12 },
      formatter: (p: { dataIndex: number }) => {
        const r = rows[p.dataIndex]
        return r.tip ?? `<b>${r.label}</b><br/>${r.mid.toFixed(3)} [${r.lo.toFixed(3)}, ${r.hi.toFixed(3)}]`
      },
    },
    legend: { show: false },
    xAxis: valueAxis(t, { name: xName, nameLocation: 'middle', nameGap: 24 }),
    yAxis: catAxis(t, rows.map((r) => r.label), { inverse: true, axisLabel: { color: t.ink2, width: 230, overflow: 'truncate' } }),
    series: [{
      type: 'custom', data: rows.map((r, i) => [i, r.lo, r.hi, r.mid]),
      // dims 1–3 drive the value (x) axis extent; dim 0 is the category row. Without this ECharts scales x
      // on the row index (0…n) and clips negative effects.
      encode: { x: [1, 2, 3], y: 0 },
      renderItem: (_: unknown, api: { value: (i: number) => number; coord: (v: number[]) => number[] }) => {
        const i = api.value(0)
        const lo = api.coord([api.value(1), i]), hi = api.coord([api.value(2), i]), m = api.coord([api.value(3), i])
        const c = api.value(1) < 0 && api.value(2) > 0 ? t.ink2 : t.series[0]
        return {
          type: 'group', children: [
            { type: 'line', shape: { x1: lo[0], y1: lo[1], x2: hi[0], y2: hi[1] }, style: { stroke: c, lineWidth: 2 } },
            { type: 'circle', shape: { cx: m[0], cy: m[1], r: 5 }, style: { fill: c, stroke: t.surface, lineWidth: 2 } },
          ],
        }
      },
      markLine: { silent: true, symbol: 'none', lineStyle: { color: t.axis, type: 'dashed' }, data: [{ xAxis: 0 }], label: { show: false } },
    }],
  })
}

interface ChartProps {
  option: (t: Tokens) => Opt
  className?: string
  height?: number
  /** Accessible table view of the plotted data (always offered). */
  table?: { columns: string[]; rows: (string | number | null)[][] }
  title?: ReactNode
  ariaLabel: string
  onClick?: (params: unknown) => void
}

export function Chart({ option, className = 'chart', height, table, ariaLabel, onClick }: ChartProps) {
  const ref = useRef<HTMLDivElement>(null)
  const inst = useRef<echarts.ECharts | null>(null)
  const { tokens } = useTheme()
  const { lang, t } = useLang()
  const [showTable, setShowTable] = useState(false)

  useEffect(() => {
    if (!ref.current || showTable) return
    const c = echarts.init(ref.current, undefined, { renderer: 'canvas', locale: lang === 'ar' ? 'AR' : 'EN' })
    inst.current = c
    const ro = new ResizeObserver(() => c.resize())
    ro.observe(ref.current)
    return () => { ro.disconnect(); c.dispose(); inst.current = null }
  }, [showTable, lang])

  useEffect(() => {
    if (!inst.current) return
    inst.current.setOption(option(tokens), { notMerge: true })
    inst.current.off('click')
    if (onClick) inst.current.on('click', onClick)
  }, [option, tokens, onClick, showTable, lang])

  return (
    <div>
      {table && (
        <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 4 }}>
          <button className="small" onClick={() => setShowTable((s) => !s)} aria-pressed={showTable}>
            {showTable ? t('Chart view') : t('Table view')}
          </button>
        </div>
      )}
      {showTable && table ? (
        <div className="table-wrap" style={{ maxHeight: height ?? 300 }}>
          <table className="data">
            <thead><tr>{table.columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
            <tbody>
              {table.rows.map((r, i) => (
                <tr key={i}>{r.map((v, j) => <td key={j} className={typeof v === 'number' ? 'num' : ''}>{v ?? '—'}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        // plot coordinates are absolute (time runs left→right in both languages); text inherits the page direction
        <div ref={ref} className={className} style={height ? { height } : undefined} role="img" aria-label={ariaLabel} />
      )}
    </div>
  )
}
