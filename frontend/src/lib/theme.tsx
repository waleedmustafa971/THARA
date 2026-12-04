import { createContext, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'

export type ThemeName = 'light' | 'dark'

export interface Tokens {
  name: ThemeName
  page: string; surface: string; surface2: string; ink: string; ink2: string; grid: string; axis: string
  accent: string; nodata: string; divMid: string
  series: string[]
  status: { good: string; warning: string; serious: string; critical: string }
  seq: string[] // sequential blue, light→dark (5 steps)
  divNeg: string[] // diverging "bad" arm (red), weak→strong
  divPos: string[] // diverging "good" arm (blue), weak→strong
}

// Reference palette (validated with the dataviz validator in both modes).
const LIGHT: Tokens = {
  name: 'light', page: '#f9f9f9', surface: '#ffffff', surface2: '#f3f3f3', ink: '#191919', ink2: '#666666',
  grid: '#e7e7e7', axis: '#c2c2c2', accent: '#257de0', nodata: '#d6d6d6', divMid: '#efefef',
  series: ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'],
  status: { good: '#0aac23', warning: '#fbb315', serious: '#f18a59', critical: '#dc3c3d' },
  seq: ['#cce3fd', '#84b9f3', '#338ced', '#1b64be', '#0e3d7e'],
  divNeg: ['#f7c4c4', '#ef8384', '#dc3c3d', '#a52728'],
  divPos: ['#b6d5f8', '#6aabf1', '#257de0', '#1757ac'],
}
const DARK: Tokens = {
  name: 'dark', page: '#0b0b0b', surface: '#191919', surface2: '#222222', ink: '#efefef', ink2: '#9c9c9c',
  grid: '#303030', axis: '#474747', accent: '#338ced', nodata: '#3a3a3a', divMid: '#383838',
  series: ['#338ced', '#e76624', '#00a888', '#d28e05', '#e24d8b', '#0aac23', '#9887ef', '#eb6263'],
  status: { good: '#0aac23', warning: '#fbb315', serious: '#f18a59', critical: '#dc3c3d' },
  // dark: low values recede toward the dark surface
  seq: ['#0e3d7e', '#1757ac', '#2370cd', '#519ced', '#9dc8f7'],
  divNeg: ['#5c2324', '#8f2e2f', '#d24546', '#f08a8b'],
  divPos: ['#173a66', '#1b64be', '#338ced', '#84b9f3'],
}

interface Ctx { theme: ThemeName; tokens: Tokens; toggle: () => void }
const ThemeCtx = createContext<Ctx>({ theme: 'light', tokens: LIGHT, toggle: () => {} })

function initial(): ThemeName {
  const stored = localStorage.getItem('thara-theme')
  if (stored === 'light' || stored === 'dark') return stored
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function ThemeProvider({ children }: { children: ReactNode }) {
  const [theme, setTheme] = useState<ThemeName>(initial)
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('thara-theme', theme)
  }, [theme])
  const toggle = () => setTheme((t) => (t === 'light' ? 'dark' : 'light'))
  return <ThemeCtx.Provider value={{ theme, tokens: theme === 'dark' ? DARK : LIGHT, toggle }}>{children}</ThemeCtx.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export const useTheme = () => useContext(ThemeCtx)

/** IPC acute food insecurity phase colours (IPC standard reference colours).
 *  Used ONLY for official IPC classifications — never for model estimates. */
export const IPC_COLORS: Record<number, string> = {
  1: '#cdfacd', 2: '#fae61e', 3: '#e67800', 4: '#c80000', 5: '#640000',
}
export const IPC_LABELS: Record<number, string> = {
  1: 'Phase 1 – Minimal', 2: 'Phase 2 – Stressed', 3: 'Phase 3 – Crisis', 4: 'Phase 4 – Emergency', 5: 'Phase 5 – Famine',
}
