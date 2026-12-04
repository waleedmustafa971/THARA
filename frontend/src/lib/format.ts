export const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)

export function fmtInt(v: unknown): string {
  return isNum(v) ? Math.round(v).toLocaleString('en-US') : '—'
}

export function fmtNum(v: unknown, d = 2): string {
  return isNum(v) ? v.toLocaleString('en-US', { maximumFractionDigits: d, minimumFractionDigits: 0 }) : '—'
}

/** share 0–1 → "41.0%" */
export function fmtPct(v: unknown, d = 1): string {
  return isNum(v) ? `${(v * 100).toFixed(d)}%` : '—'
}

/** value already in percent units */
export function fmtPctRaw(v: unknown, d = 0): string {
  return isNum(v) ? `${v.toFixed(d)}%` : '—'
}

export function fmtPeople(v: unknown): string {
  if (!isNum(v)) return '—'
  const a = Math.abs(v)
  if (a >= 1e6) return `${(v / 1e6).toFixed(a >= 1e7 ? 1 : 2)}M`
  if (a >= 1e3) return `${(v / 1e3).toFixed(a >= 1e5 ? 0 : 1)}k`
  return Math.round(v).toString()
}

export function fmtDate(v: unknown): string {
  if (!v || typeof v !== 'string' || v === 'NaT') return '—'
  return v.slice(0, 10)
}

export function fmtMonth(v: unknown): string {
  if (!v || typeof v !== 'string' || v === 'NaT') return '—'
  const d = new Date(v.slice(0, 10) + 'T00:00:00Z')
  return d.toLocaleDateString('en-GB', { month: 'short', year: 'numeric', timeZone: 'UTC' })
}

export function daysAgo(iso: unknown): string {
  if (!iso || typeof iso !== 'string') return 'never'
  const d = (Date.now() - new Date(iso).getTime()) / 86400000
  if (d < 1) return 'today'
  return `${Math.floor(d)} d ago`
}

export const humanize = (s: string) => s.replace(/_/g, ' ')

/** Probability from a finite posterior sample: never shown as exactly 0 or 1. */
export function fmtProb(v: unknown): string {
  if (!isNum(v)) return '—'
  if (v >= 0.995) return '> 0.99'
  if (v <= 0.005) return '< 0.01'
  return v.toFixed(2)
}
