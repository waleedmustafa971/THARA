import { useMemo } from 'react'
import { useApi } from './api'
import type { J } from './api'

/** Fetch a map layer and index its values by locality p-code. */
export function useLayer(layer: string) {
  const res = useApi<J>(`/api/v1/map/layer/${layer}`)
  const values = useMemo(() => {
    const v: Record<string, unknown> = {}
    for (const r of res.data?.values ?? []) v[r.geo_id] = r.value
    return v
  }, [res.data])
  const rows = useMemo(() => {
    const m: Record<string, J> = {}
    for (const r of res.data?.values ?? []) m[r.geo_id] = r
    return m
  }, [res.data])
  return { ...res, values, rows }
}
