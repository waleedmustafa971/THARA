import { useEffect, useState } from 'react'

// API base: same origin by default (dev proxy / reverse proxy); override with VITE_API_BASE.
const BASE: string = (import.meta.env.VITE_API_BASE as string | undefined) ?? ''

// API payloads are dynamic JSON documents described in /api/v1 OpenAPI docs.
// eslint-disable-next-line @typescript-eslint/no-explicit-any
export type J = any

const cache = new Map<string, Promise<J>>()

/** Static demo snapshot mode (VITE_DEMO=1): GETs are served from /demo/*.json exported by `python -m thara.demo`. */
export const DEMO = import.meta.env.VITE_DEMO === '1'
export const demoKey = (path: string) => path.replace(/^\/api\/v1\//, '').replace(/[^A-Za-z0-9]+/g, '_').replace(/^_+|_+$/g, '')

export async function getJSON(path: string, useCache = true): Promise<J> {
  if (useCache && cache.has(path)) return cache.get(path)!
  const url = DEMO ? `${import.meta.env.BASE_URL}demo/${demoKey(path)}.json` : BASE + path
  const p = fetch(url).then(async (r) => {
    if (DEMO && !r.ok) throw new Error('This view is not included in the static demo snapshot.')
    if (!r.ok) throw new Error(`${r.status} ${r.statusText}: ${(await r.text()).slice(0, 300)}`)
    return r.json()
  })
  if (useCache) {
    cache.set(path, p)
    p.catch(() => cache.delete(path))
  }
  return p
}

export async function postJSON(path: string, body: unknown): Promise<J> {
  if (DEMO) throw new Error('Not available in the static demo snapshot — run the THARA API to use simulations and optimisation.')
  const r = await fetch(BASE + path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!r.ok) throw new Error(`${r.status} ${r.statusText}: ${(await r.text()).slice(0, 400)}`)
  return r.json()
}

export function useApi<T = J>(path: string | null) {
  const [state, setState] = useState<{ data: T | null; error: string | null; loading: boolean }>({
    data: null, error: null, loading: !!path,
  })
  useEffect(() => {
    if (!path) return
    let alive = true
    setState((s) => ({ ...s, loading: true, error: null }))
    getJSON(path)
      .then((d) => alive && setState({ data: d as T, error: null, loading: false }))
      .catch((e: Error) => alive && setState({ data: null, error: e.message, loading: false }))
    return () => { alive = false }
  }, [path])
  return state
}
