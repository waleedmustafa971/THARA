import { useMemo } from 'react'
import { tr, useLang } from './i18n'
import { IPC_COLORS, IPC_LABELS, useTheme } from './theme'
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

const pct = (v: unknown) => (num(v) === null ? tr('no data') : `${((v as number) * 100).toFixed(0)}%`)

export function scaleFor(layer: string, t: Tokens): Scale {
  switch (layer) {
    case 'ipc_official':
      return {
        title: tr('Official IPC area phase'), format: (v) => (num(v) ? tr(IPC_LABELS[v as number]) : tr('not classified')),
        color: (v) => (num(v) ? IPC_COLORS[v as number] ?? null : null),
        legend: [1, 2, 3, 4, 5].map((p) => ({ color: IPC_COLORS[p], label: tr(IPC_LABELS[p]) })),
      }
    case 'ipc_phase3plus':
      return binned([0.1, 0.2, 0.3, 0.5], t.seq, ['< 10%', '10–20%', '20–30%', '30–50%', '≥ 50%'],
        tr('Population in IPC Phase 3+ (share)'), pct)
    case 'model_risk':
    case 'model_phase4':
      return binned([0.2, 0.4, 0.6, 0.8], t.seq, ['< 0.2', '0.2–0.4', '0.4–0.6', '0.6–0.8', '≥ 0.8'],
        tr(layer === 'model_risk' ? 'Model: P(Phase 3+ share ≥ 20%)' : 'Model: P(Phase 4+ share ≥ 20%)'),
        (v) => (num(v) === null ? tr('no estimate') : (v as number).toFixed(2)))
    case 'env_stress':
      return binned([-1, -0.5, 0.5, 1, 2], [t.divPos[2], t.divPos[0], t.divMid, t.divNeg[0], t.divNeg[2], t.divNeg[3]],
        [tr('< −1 (wetter/greener)'), tr('−1 to −0.5'), tr('−0.5 to 0.5 (normal)'), tr('0.5 to 1'), tr('1 to 2'), tr('≥ 2 (severe stress)')],
        tr('Environmental stress index (z)'), (v) => (num(v) === null ? tr('no data / off-season') : (v as number).toFixed(2)))
    case 'rainfall':
      return binned([60, 80, 90, 110, 130], [t.divNeg[3], t.divNeg[2], t.divNeg[0], t.divMid, t.divPos[0], t.divPos[2]],
        ['< 60%', '60–80%', '80–90%', tr('90–110% (normal)'), '110–130%', '≥ 130%'],
        tr('Seasonal rainfall, % of normal'), (v) => (num(v) === null ? tr('no data') : `${(v as number).toFixed(0)}%`))
    case 'prices': {
      // feature is a log change; convert to % for display and binning
      const toPct = (v: unknown) => (num(v) === null ? null : Math.expm1(v as number))
      const s = binned([-0.2, -0.05, 0.05, 0.25, 0.5, 1], [t.divPos[2], t.divPos[0], t.divMid, t.divNeg[0], t.divNeg[1], t.divNeg[2], t.divNeg[3]],
        ['< −20%', '−20 to −5%', '±5%', '5–25%', '25–50%', '50–100%', '≥ 100%'], tr('Retail sorghum price, year-on-year'),
        (v) => (num(v) === null ? tr('no market data') : `${((toPct(v) as number) * 100).toFixed(0)}%`))
      return { ...s, color: (v) => s.color(toPct(v)) }
    }
    case 'displacement':
      return binned([0.05, 0.2, 0.5, 1], t.seq, ['< 5%', '5–20%', '20–50%', '50–100%', '≥ 100%'],
        tr('IDPs as share of baseline population'), pct)
    case 'crop_vegetation':
      return binned([-1.5, -0.5, 0.5, 1.5], [t.divNeg[3], t.divNeg[1], t.divMid, t.divPos[1], t.divPos[3]],
        [tr('< −1.5 (much less green)'), tr('−1.5 to −0.5'), tr('−0.5 to 0.5 (normal)'), tr('0.5 to 1.5'), tr('≥ 1.5 (much greener)')],
        tr('Cropland vegetation, season FPAR anomaly (z)'), (v) => (num(v) === null ? tr('no cropland / no data') : (v as number).toFixed(2)))
    case 'wasting_2018':
      // WHO/UNICEF 2018 prevalence thresholds for wasting
      return binned([2.5, 5, 10, 15], t.seq, [tr('< 2.5% (very low)'), tr('2.5–5% (low)'), tr('5–10% (medium)'), tr('10–15% (high)'), tr('≥ 15% (very high)')],
        tr('Child wasting (WHZ < −2), 2018'), (v) => (num(v) === null ? tr('not surveyed / not matched') : `${(v as number).toFixed(1)}%`))
    case 'access_watch': {
      const m: Record<string, [string, string]> = {
        high: [t.status.critical, tr('High: 3 or more warning signals')],
        watch: [t.status.warning, tr('Watch: 2 warning signals')],
        // low is neutral, not green: few signals raised is not evidence that access is good
        low: [t.axis, tr('Low: 0–1 warning signals')],
        'insufficient evidence': [t.divMid, tr('Insufficient evidence: under 3 signals observed')],
      }
      return {
        title: tr('Health and humanitarian access watch'), format: (v) => (typeof v === 'string' ? m[v]?.[1] ?? v : tr('no data')),
        color: (v) => (typeof v === 'string' ? m[v]?.[0] ?? null : null),
        legend: Object.values(m).map(([color, label]) => ({ color, label })),
      }
    }
    case 'hospital_access':
      return binned([0.1, 0.25, 0.5, 0.75], [t.divNeg[3], t.divNeg[1], t.divMid, t.divPos[1], t.divPos[3]],
        ['< 10%', '10–25%', '25–50%', '50–75%', '≥ 75%'], tr('Population within 1 hour of a hospital (potential)'),
        (v) => (num(v) === null ? tr('not covered') : `${((v as number) * 100).toFixed(0)}%`))
    case 'partners_change': {
      const toPct = (v: unknown) => (num(v) === null ? null : Math.expm1(v as number))
      const s = binned([-0.5, -0.3, -0.1, 0.1, 0.3], [t.divNeg[3], t.divNeg[2], t.divNeg[0], t.divMid, t.divPos[0], t.divPos[2]],
        [tr('fell by more than half'), tr('fell 30–50%'), tr('fell 10–30%'), tr('stable (±10%)'), '+10–30%', tr('rose by 30% or more')],
        tr('Organisations reporting, change'), (v) => (num(v) === null ? tr('no data') : `${((toPct(v) as number) * 100).toFixed(0)}%`))
      return { ...s, color: (v) => s.color(toPct(v)) }
    }
    case 'population_ratio':
      return binned([0.5, 0.8, 1.25, 2], [t.divPos[2], t.divPos[0], t.divMid, t.divNeg[0], t.divNeg[2]],
        [tr('< 0.5 (WorldPop much lower)'), '0.5–0.8', tr('0.8–1.25 (agree)'), '1.25–2', tr('≥ 2 (WorldPop much higher)')],
        tr('WorldPop ÷ COD-PS population'), (v) => (num(v) === null ? tr('no data') : (v as number).toFixed(2)))
    case 'verified_incidents':
      return binned([2, 5, 10, 25], t.seq, ['1', '2–4', '5–9', '10–24', '≥ 25'],
        tr('Documented incidents, last 12 months'), (v) => (num(v) === null ? tr('none documented (not the same as none)') : String(v)))
    case 'lisa_level':
    case 'lisa_change': {
      const lvl = layer === 'lisa_level'
      const m: Record<string, [string, string]> = {
        'High-High': [t.divNeg[3], tr(lvl ? 'High-High: high among high neighbours' : 'High-High: deteriorating among deteriorating neighbours')],
        'High-Low': [t.divNeg[1], tr(lvl ? 'High-Low: high, neighbours low' : 'High-Low: deteriorating, neighbours improving')],
        'Low-High': [t.divPos[1], tr(lvl ? 'Low-High: low, neighbours high' : 'Low-High: improving, neighbours deteriorating')],
        'Low-Low': [t.divPos[3], tr(lvl ? 'Low-Low: low among low neighbours' : 'Low-Low: improving among improving neighbours')],
        'not significant': [t.divMid, tr('Not significant (p ≥ 0.05)')],
      }
      return {
        title: tr(lvl ? 'Local clusters of Phase 3+ share (LISA)' : 'Local clusters of change in Phase 3+ share (LISA)'),
        format: (v) => (typeof v === 'string' ? m[v]?.[1] ?? v : tr('no data')),
        color: (v) => (typeof v === 'string' ? m[v]?.[0] ?? null : null),
        legend: Object.values(m).map(([color, label]) => ({ color, label })),
      }
    }
    case 'coverage': {
      const m: Record<string, [string, string]> = {
        well_observed: [t.status.good, `✓ ${tr('Well observed')}`],
        partially_observed: [t.status.warning, `◐ ${tr('Partially observed')}`],
        poorly_observed: [t.status.serious, `! ${tr('Poorly observed')}`],
        not_sufficiently_observed: [t.status.critical, `✕ ${tr('Not sufficiently observed')}`],
      }
      return {
        title: tr('Data coverage status'), format: (v) => (typeof v === 'string' ? m[v]?.[1] ?? v : tr('unknown')),
        color: (v) => (typeof v === 'string' ? m[v]?.[0] ?? null : null),
        legend: Object.values(m).map(([color, label]) => ({ color, label })),
      }
    }
    default:
      return binned([], [t.seq[2]], [tr('value')], layer, (v) => String(v))
  }
}

/** Scale for a layer in the current theme and language. */
export function useScale(layer: string): Scale {
  const { tokens } = useTheme()
  const { lang } = useLang()
  return useMemo(() => scaleFor(layer, tokens), [layer, tokens, lang]) // eslint-disable-line react-hooks/exhaustive-deps
}
