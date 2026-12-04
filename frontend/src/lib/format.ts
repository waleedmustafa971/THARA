import { getLang, ltr } from './i18n'

export const isNum = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)

// Western (Latin) digits in both languages; Arabic month names and units in Arabic.
const loc = () => (getLang() === 'ar' ? 'ar-u-nu-latn' : 'en-US')

export function fmtInt(v: unknown): string {
  return isNum(v) ? Math.round(v).toLocaleString(loc()) : '—'
}

export function fmtNum(v: unknown, d = 2): string {
  return isNum(v) ? v.toLocaleString(loc(), { maximumFractionDigits: d, minimumFractionDigits: 0 }) : '—'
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
  const ar = getLang() === 'ar'
  if (a >= 1e6) return `${(v / 1e6).toFixed(a >= 1e7 ? 1 : 2)}${ar ? ' مليون' : 'M'}`
  if (a >= 1e3) return `${(v / 1e3).toFixed(a >= 1e5 ? 0 : 1)}${ar ? ' ألف' : 'k'}`
  return Math.round(v).toString()
}

export function fmtDate(v: unknown): string {
  if (!v || typeof v !== 'string' || v === 'NaT') return '—'
  return ltr(v.slice(0, 10))
}

export function fmtMonth(v: unknown): string {
  if (!v || typeof v !== 'string' || v === 'NaT') return '—'
  const d = new Date(v.slice(0, 10) + 'T00:00:00Z')
  return d.toLocaleDateString(getLang() === 'ar' ? 'ar-u-nu-latn' : 'en-GB', { month: 'short', year: 'numeric', timeZone: 'UTC' })
}

/** Arabic count of days with the correct noun form (1, 2, 3–10, 11+). */
function arDays(n: number): string {
  if (n === 1) return 'منذ يوم'
  if (n === 2) return 'منذ يومين'
  if (n % 100 >= 3 && n % 100 <= 10) return `منذ ${n} أيام`
  return `منذ ${n} يومًا`
}

export function daysAgo(iso: unknown): string {
  const ar = getLang() === 'ar'
  if (!iso || typeof iso !== 'string') return ar ? 'لم يُجلب قط' : 'never'
  const d = (Date.now() - new Date(iso).getTime()) / 86400000
  if (d < 1) return ar ? 'اليوم' : 'today'
  return ar ? arDays(Math.floor(d)) : `${Math.floor(d)} d ago`
}

export const humanize = (s: string) => s.replace(/_/g, ' ')

/** Probability from a finite posterior sample: never shown as exactly 0 or 1. */
export function fmtProb(v: unknown): string {
  if (!isNum(v)) return '—'
  if (v >= 0.995) return '> 0.99'
  if (v <= 0.005) return '< 0.01'
  return v.toFixed(2)
}
