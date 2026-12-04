import { IPC_COLORS, IPC_LABELS } from './theme'
import type { Tokens } from './theme'

export interface Scale {
  color: (v: unknown) => string | null // null → no data (never coloured as zero)
  legend: { color: string; label: string }[]
  title: string
  format: (v: unknown) => string
}

const num = (v: unknown) => (typeof v === 'number' && Number.isFinite(v) ? v : null)

function binned(breaks: number[], colors: string[], labels: string[], title: string, format: (v: unknown) => string): Scale {
  return {
    title, format,
    color: (v) => {
      const x = num(v)
      if (x === null) return null
      let i = 0
      while (i < breaks.length && x >= breaks[i]) i++
      return colors[i]
    },
    legend: colors.map((c, i) => ({ color: c, label: labels[i] })),
  }
}

const pct = (v: unknown) => (num(v) === null ? 'no data' : `${((v as number) * 100).toFixed(0)}%`)

export function scaleFor(layer: string, t: Tokens): Scale {
  switch (layer) {
    case 'ipc_official':
      return {
        title: 'Official IPC area phase', format: (v) => (num(v) ? IPC_LABELS[v as number] : 'not classified'),
        color: (v) => (num(v) ? IPC_COLORS[v as number] ?? null : null),
        legend: [1, 2, 3, 4, 5].map((p) => ({ color: IPC_COLORS[p], label: IPC_LABELS[p] })),
      }
    case 'ipc_phase3plus':
      return binned([0.1, 0.2, 0.3, 0.5], t.seq, ['< 10%', '10–20%', '20–30%', '30–50%', '≥ 50%'],
        'Population in IPC Phase 3+ (share)', pct)
    case 'model_risk':
    case 'model_phase4':
      return binned([0.2, 0.4, 0.6, 0.8], t.seq, ['< 0.2', '0.2–0.4', '0.4–0.6', '0.6–0.8', '≥ 0.8'],
        layer === 'model_risk' ? 'Model: P(Phase 3+ share ≥ 20%)' : 'Model: P(Phase 4+ share ≥ 20%)',
        (v) => (num(v) === null ? 'no estimate' : (v as number).toFixed(2)))
    case 'env_stress':
      return binned([-1, -0.5, 0.5, 1, 2], [t.divPos[2], t.divPos[0], t.divMid, t.divNeg[0], t.divNeg[2], t.divNeg[3]],
        ['< −1 (wetter/greener)', '−1 to −0.5', '−0.5 to 0.5 (normal)', '0.5 to 1', '1 to 2', '≥ 2 (severe stress)'],
        'Environmental stress index (z)', (v) => (num(v) === null ? 'no data / off-season' : (v as number).toFixed(2)))
    case 'rainfall':
      return binned([60, 80, 90, 110, 130], [t.divNeg[3], t.divNeg[2], t.divNeg[0], t.divMid, t.divPos[0], t.divPos[2]],
        ['< 60%', '60–80%', '80–90%', '90–110% (normal)', '110–130%', '≥ 130%'],
        'Seasonal rainfall, % of normal', (v) => (num(v) === null ? 'no data' : `${(v as number).toFixed(0)}%`))
    case 'prices': {
      // feature is a log change; convert to % for display and binning
      const toPct = (v: unknown) => (num(v) === null ? null : Math.expm1(v as number))
      const s = binned([-0.2, -0.05, 0.05, 0.25, 0.5, 1], [t.divPos[2], t.divPos[0], t.divMid, t.divNeg[0], t.divNeg[1], t.divNeg[2], t.divNeg[3]],
        ['< −20%', '−20 to −5%', '±5%', '5–25%', '25–50%', '50–100%', '≥ 100%'], 'Retail sorghum price, year-on-year',
        (v) => (num(v) === null ? 'no market data' : `${((toPct(v) as number) * 100).toFixed(0)}%`))
      return { ...s, color: (v) => s.color(toPct(v)) }
    }
    case 'displacement':
      return binned([0.05, 0.2, 0.5, 1], t.seq, ['< 5%', '5–20%', '20–50%', '50–100%', '≥ 100%'],
        'IDPs as share of baseline population', pct)
    case 'lisa_level':
    case 'lisa_change': {
      const hi = layer === 'lisa_level' ? 'high' : 'deteriorating'
      const lo = layer === 'lisa_level' ? 'low' : 'improving'
      const m: Record<string, [string, string]> = {
        'High-High': [t.divNeg[3], `High-High: ${hi} among ${hi} neighbours`],
        'High-Low': [t.divNeg[1], `High-Low: ${hi}, neighbours ${lo}`],
        'Low-High': [t.divPos[1], `Low-High: ${lo}, neighbours ${hi}`],
        'Low-Low': [t.divPos[3], `Low-Low: ${lo} among ${lo} neighbours`],
        'not significant': [t.divMid, 'Not significant (p ≥ 0.05)'],
      }
      return {
        title: layer === 'lisa_level' ? 'Local clusters of Phase 3+ share (LISA)' : 'Local clusters of change in Phase 3+ share (LISA)',
        format: (v) => (typeof v === 'string' ? m[v]?.[1] ?? v : 'no data'),
        color: (v) => (typeof v === 'string' ? m[v]?.[0] ?? null : null),
        legend: Object.values(m).map(([color, label]) => ({ color, label })),
      }
    }
    case 'coverage': {
      const m: Record<string, [string, string]> = {
        well_observed: [t.status.good, '✓ Well observed'],
        partially_observed: [t.status.warning, '◐ Partially observed'],
        poorly_observed: [t.status.serious, '! Poorly observed'],
        not_sufficiently_observed: [t.status.critical, '✕ Not sufficiently observed'],
      }
      return {
        title: 'Data coverage status', format: (v) => (typeof v === 'string' ? m[v]?.[1] ?? v : 'unknown'),
        color: (v) => (typeof v === 'string' ? m[v]?.[0] ?? null : null),
        legend: Object.values(m).map(([color, label]) => ({ color, label })),
      }
    }
    default:
      return binned([], [t.seq[2]], ['value'], layer, (v) => String(v))
  }
}
