import { useCallback, useMemo } from 'react'
import { useApi } from './api'
import type { J } from './api'
import { tx, useLang } from './i18n'

/**
 * Place names in the interface language. Arabic names come from the OCHA COD-AB gazetteer (geo_units.name_ar),
 * so every locality and state has an official Arabic name; English is the fallback when an id is unknown.
 */
export function useNames() {
  const { lang } = useLang()
  const locs = useApi<J[]>(lang === 'ar' ? '/api/v1/geography/localities' : null)
  const states = useApi<J[]>(lang === 'ar' ? '/api/v1/geography/states' : null)
  const maps = useMemo(() => {
    const byId: Record<string, string> = {}
    const stateByEn: Record<string, string> = {}
    for (const s of states.data ?? []) { byId[s.geo_id] = s.name_ar; stateByEn[s.name_en] = s.name_ar }
    for (const l of locs.data ?? []) byId[l.geo_id] = l.name_ar
    byId.SD = 'السودان'
    return { byId, stateByEn }
  }, [locs.data, states.data])

  /** Locality or state name by p-code (falls back to the given English name). */
  const place = useCallback((geoId?: string | null, en?: string | null): string => {
    if (lang === 'ar' && geoId && maps.byId[geoId]) return maps.byId[geoId]
    return en ?? geoId ?? '—'
  }, [lang, maps])

  /** State name from its English name (API rows often carry adm1_name only). */
  const stateName = useCallback((en?: string | null, adm1Id?: string | null): string => {
    if (lang === 'ar') {
      if (adm1Id && maps.byId[adm1Id]) return maps.byId[adm1Id]
      if (en && maps.stateByEn[en]) return maps.stateByEn[en]
    }
    return en ?? '—'
  }, [lang, maps])

  /** Market names: a fixed glossary of the 20 WFP markets (they are towns, not localities). */
  const market = useCallback((en?: string | null): string => tx(en), [lang]) // eslint-disable-line react-hooks/exhaustive-deps

  return { place, stateName, market }
}
