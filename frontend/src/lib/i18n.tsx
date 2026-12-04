/**
 * English / Arabic interface.
 *
 * * `t('English text', { var })` looks the English string up in the Arabic dictionary (lib/ar.ts) and
 *   interpolates `{var}` placeholders. A string without an Arabic entry falls back to English and is
 *   recorded in `window.__tharaMissing` (the Playwright Arabic suite fails on any missing entry).
 * * `<L en={…} ar={…} />` is for rich paragraphs (bold, links, live numbers) that read better written
 *   in full in each language than assembled from fragments.
 * * The choice is stored in localStorage ('thara-lang'); <html lang dir> follow it, so the layout is
 *   mirrored with CSS logical properties. Numbers keep Western digits in both languages (as used in
 *   Sudanese digital media and on the charts); month names are Arabic.
 *
 * Data from the sources (dataset titles, market names without an entry, model ids) stays in its original language.
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import type { ReactNode } from 'react'
import { AR } from './ar'

export type Lang = 'en' | 'ar'
type Vars = Record<string, string | number | null | undefined>

let current: Lang = (typeof localStorage !== 'undefined' && localStorage.getItem('thara-lang') === 'ar') ? 'ar' : 'en'
/** Current language for plain (non-hook) helpers such as number formatting. */
export const getLang = (): Lang => current

declare global {
  interface Window { __tharaMissing?: Set<string> }
}

// Arabic block U+0600–U+06FF; left-to-right isolate U+2066 and pop-directional-isolate U+2069 (built from code points
// so that no invisible characters sit in the source)
const ARABIC = new RegExp('[' + String.fromCharCode(0x600) + '-' + String.fromCharCode(0x6ff) + ']')
const DIGIT = /[0-9]/
const LRI = String.fromCharCode(0x2066)
const PDI = String.fromCharCode(0x2069)
/**
 * Inside Arabic text, digits that follow Arabic letters become "Arabic numbers" under the Unicode bidi algorithm,
 * so "2026-02-01" would display as "01-02-2026". Numeric values are therefore wrapped in a left-to-right isolate
 * (LRI … PDI). Values containing Arabic letters are left as they are.
 */
export function ltr(v: string): string {
  return current === 'ar' && DIGIT.test(v) && !ARABIC.test(v) ? LRI + v + PDI : v
}

// A number with an optional comparison sign, sign, percent/plus suffix, and an optional "–" range end:
// "< −1", "3+", "20%", "0.5–1", "2015–2022", "≥ 100%", and with a variable name: "p ≥ 0.5".
const NUM_RUN = /(?:[A-Za-z]\s?(?=[<>≤≥=]))?(?:[<>≤≥±=]\s?)?[+−-]?\d[\d.,]*(?:\s?[%+])?(?:\s?[–-]\s?[+−-]?\d[\d.,]*(?:\s?[%+])?)?/g

/** In Arabic text, keep each numeric run (with its signs and range dash) in left-to-right order. */
export function ltrRuns(s: string): string {
  if (current !== 'ar' || !ARABIC.test(s)) return s
  return s.replace(NUM_RUN, (m) => LRI + m + PDI)
}

function interpolate(s: string, vars?: Vars): string {
  if (!vars) return s
  return s.replace(/\{(\w+)\}/g, (m, k) => (k in vars ? ltr(String(vars[k] ?? '—')) : m))
}

/** Translate for the current language (usable outside React components). */
export function tr(en: string, vars?: Vars, lang: Lang = current): string {
  if (lang === 'en') return interpolate(en, vars)
  const ar = AR[en]
  if (ar === undefined) {
    if (typeof window !== 'undefined') (window.__tharaMissing ??= new Set()).add(en)
    return interpolate(en, vars)
  }
  return interpolate(ltrRuns(ar), vars)
}

interface Ctx { lang: Lang; setLang: (l: Lang) => void; t: (en: string, vars?: Vars) => string; rtl: boolean }
const LangCtx = createContext<Ctx>({ lang: 'en', setLang: () => {}, t: (s, v) => interpolate(s, v), rtl: false })

function apply(lang: Lang) {
  current = lang
  const el = document.documentElement
  el.lang = lang
  el.dir = lang === 'ar' ? 'rtl' : 'ltr'
}

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<Lang>(current)
  current = lang // keep plain helpers in step during this render
  useEffect(() => { apply(lang) }, [lang])
  const setLang = useCallback((l: Lang) => {
    localStorage.setItem('thara-lang', l)
    apply(l)
    setLangState(l)
  }, [])
  const t = useCallback((en: string, vars?: Vars) => tr(en, vars, lang), [lang])
  const value = useMemo(() => ({ lang, setLang, t, rtl: lang === 'ar' }), [lang, setLang, t])
  return <LangCtx.Provider value={value}>{children}</LangCtx.Provider>
}

export const useLang = () => useContext(LangCtx)
/** Translation function; its identity changes with the language (use it in chart-option deps). */
export const useT = () => useContext(LangCtx).t

/** Rich text written separately in each language. */
export function L({ en, ar }: { en: ReactNode; ar: ReactNode }) {
  return <>{useContext(LangCtx).lang === 'ar' ? ar : en}</>
}

/** Pick a value by language (strings, arrays, objects). */
export function usePick() {
  const { lang } = useContext(LangCtx)
  return useCallback(<T,>(en: T, ar: T): T => (lang === 'ar' ? ar : en), [lang])
}

/** Soft translation for text that comes from data (API labels, market names): no missing-entry tracking. */
export function tx(s: string | null | undefined): string {
  if (s == null) return '—'
  if (current === 'en') return s
  return ltrRuns(AR[s] ?? s)
}

const MONTHS_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const MONTHS_AR = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر']
/** IPC analysis labels such as "Jan 2026" → "يناير 2026". */
export function analysisLabel(s: unknown): string {
  if (typeof s !== 'string') return '—'
  if (current === 'en') return s
  return s.replace(/\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\b/g, (m) => MONTHS_AR[MONTHS_EN.indexOf(m.slice(0, 3))])
}
