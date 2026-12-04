import { Map as MlMap, setWorkerUrl } from 'maplibre-gl'
import type { GeoJSONSource, MapMouseEvent, StyleSpecification } from 'maplibre-gl'
import 'maplibre-gl/dist/maplibre-gl.css'
// MapLibre resolves its (self-contained) module worker relative to its own bundle URL, which breaks
// under Vite pre-bundling and production chunking; point it at an explicitly emitted asset instead.
import workerUrl from 'maplibre-gl/dist/maplibre-gl-worker.mjs?url'

setWorkerUrl(workerUrl)

/** 45° hatch tile (16×16 px at 2× pixel ratio) for no-data polygons. */
function hatch(bg: string, ink: string): ImageData {
  const n = 16
  const c = document.createElement('canvas')
  c.width = n; c.height = n
  const g = c.getContext('2d')!
  g.fillStyle = bg
  g.fillRect(0, 0, n, n)
  g.strokeStyle = ink
  g.lineWidth = 1.5
  g.beginPath()
  for (const o of [-n, 0, n]) { g.moveTo(o, n); g.lineTo(o + n, 0) }
  g.stroke()
  return g.getImageData(0, 0, n, n)
}
import { useEffect, useMemo, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { useApi } from '../lib/api'
import type { J } from '../lib/api'
import type { Scale } from '../lib/scales'
import { useLang } from '../lib/i18n'
import { useNames } from '../lib/names'
import { useTheme } from '../lib/theme'
import { ErrorBox, Loading } from './ui'

/**
 * Choropleth of Sudan localities (OCHA COD-AB). No external basemap tiles are loaded:
 * the map is fully offline and reveals nothing about the user to third parties.
 * Missing values are drawn as hatched "no data", never as the zero colour.
 */
export function SudanMap({
  values, scale, onSelect, selected, tooltip, short = false, note,
}: {
  values: Record<string, unknown>
  scale: Scale
  onSelect?: (geoId: string) => void
  selected?: string | null
  tooltip?: (geoId: string, props: Record<string, unknown>) => ReactNode
  short?: boolean
  note?: ReactNode
}) {
  const adm2 = useApi<J>('/api/v1/geography/geojson?level=2')
  const adm1 = useApi<J>('/api/v1/geography/geojson?level=1')
  const box = useRef<HTMLDivElement>(null)
  const map = useRef<MlMap | null>(null)
  const [ready, setReady] = useState(false)
  const [hover, setHover] = useState<{ x: number; y: number; id: string; props: Record<string, unknown> } | null>(null)
  const { tokens } = useTheme()
  const { t } = useLang()
  const { place, stateName } = useNames()
  const onSelectRef = useRef(onSelect)
  onSelectRef.current = onSelect

  const coloured = useMemo(() => {
    if (!adm2.data) return null
    return {
      type: 'FeatureCollection',
      features: adm2.data.features.map((f: J) => {
        const v = values[f.properties.geo_id]
        const c = scale.color(v)
        return { ...f, properties: { ...f.properties, _c: c ?? tokens.nodata, _nd: c ? 0 : 1 } }
      }),
    }
  }, [adm2.data, values, scale, tokens])

  // create map once data present
  useEffect(() => {
    if (!box.current || !adm2.data || !adm1.data || map.current) return
    const style: StyleSpecification = {
      version: 8, sources: {},
      layers: [{ id: 'bg', type: 'background', paint: { 'background-color': tokens.surface } }],
    }
    const m = new MlMap({
      container: box.current, style, bounds: [21.8, 8.6, 38.7, 22.3], fitBoundsOptions: { padding: 16 },
      attributionControl: false, dragRotate: false, pitchWithRotate: false, maxZoom: 10, minZoom: 3,
    })
    map.current = m
    m.on('load', () => {
      m.addSource('loc', { type: 'geojson', data: { type: 'FeatureCollection', features: [] }, promoteId: 'geo_id' })
      m.addSource('adm1', { type: 'geojson', data: adm1.data })
      m.addImage('nodata-hatch', hatch(tokens.nodata, tokens.ink2), { pixelRatio: 2 })
      m.addLayer({ id: 'loc-fill', type: 'fill', source: 'loc', paint: { 'fill-color': ['get', '_c'], 'fill-opacity': 1 } })
      // no-data polygons carry a hatch so they can never be mistaken for a low or "normal" value
      m.addLayer({ id: 'loc-nodata', type: 'fill', source: 'loc', filter: ['==', ['get', '_nd'], 1], paint: { 'fill-pattern': 'nodata-hatch' } })
      m.addLayer({ id: 'loc-line', type: 'line', source: 'loc', paint: { 'line-color': tokens.surface, 'line-width': 0.6 } })
      m.addLayer({ id: 'adm1-line', type: 'line', source: 'adm1', paint: { 'line-color': tokens.ink2, 'line-width': 1.3 } })
      m.addLayer({ id: 'loc-hover', type: 'line', source: 'loc', paint: { 'line-color': tokens.ink, 'line-width': 1.5 }, filter: ['==', ['get', 'geo_id'], ''] })
      m.addLayer({ id: 'loc-sel', type: 'line', source: 'loc', paint: { 'line-color': tokens.accent, 'line-width': 3 }, filter: ['==', ['get', 'geo_id'], ''] })
      m.on('mousemove', 'loc-fill', (e: MapMouseEvent & { features?: J[] }) => {
        const f = e.features?.[0]
        if (!f) return
        m.getCanvas().style.cursor = 'pointer'
        m.setFilter('loc-hover', ['==', ['get', 'geo_id'], f.properties.geo_id])
        setHover({ x: e.point.x, y: e.point.y, id: f.properties.geo_id, props: f.properties })
      })
      m.on('mouseleave', 'loc-fill', () => {
        m.getCanvas().style.cursor = ''
        m.setFilter('loc-hover', ['==', ['get', 'geo_id'], ''])
        setHover(null)
      })
      m.on('click', 'loc-fill', (e: MapMouseEvent & { features?: J[] }) => {
        const id = e.features?.[0]?.properties?.geo_id
        if (id && onSelectRef.current) onSelectRef.current(id)
      })
      setReady(true)
    })
    return () => { m.remove(); map.current = null; setReady(false) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [adm2.data, adm1.data])

  const [drawn, setDrawn] = useState(false)
  useEffect(() => {
    const m = map.current
    if (!ready || !m || !coloured) return
    setDrawn(false)
    ;(m.getSource('loc') as GeoJSONSource).setData(coloured as never)
    m.once('idle', () => setDrawn(true))
  }, [ready, coloured])

  useEffect(() => {
    const m = map.current
    if (!ready || !m) return
    m.setPaintProperty('bg', 'background-color', tokens.surface)
    m.updateImage('nodata-hatch', hatch(tokens.nodata, tokens.ink2))
    m.setPaintProperty('loc-line', 'line-color', tokens.surface)
    m.setPaintProperty('adm1-line', 'line-color', tokens.ink2)
    m.setPaintProperty('loc-hover', 'line-color', tokens.ink)
    m.setPaintProperty('loc-sel', 'line-color', tokens.accent)
  }, [ready, tokens])

  useEffect(() => {
    if (!ready || !map.current) return
    map.current.setFilter('loc-sel', ['==', ['get', 'geo_id'], selected ?? ''])
  }, [ready, selected])

  if (adm2.error) return <ErrorBox error={adm2.error} />
  return (
    <div className={`map-wrap ${short ? 'short' : ''}`} data-map-ready={drawn ? '1' : '0'}>
      {!adm2.data && <Loading what="boundaries" />}
      <div ref={box} dir="ltr" style={{ position: 'absolute', inset: 0 }} aria-label={t('Map of Sudan localities: {title}', { title: scale.title })} role="img" />
      {hover && (
        <div className="map-tip" style={{ left: Math.min(hover.x + 14, (box.current?.clientWidth ?? 600) - 290), top: hover.y + 14 }}>
          <b>{place(hover.id, String(hover.props.name_en))}</b> <span className="muted">· {stateName(String(hover.props.adm1_name), String(hover.props.adm1_id))}</span>
          <div>{scale.title}: <b>{scale.format(values[hover.id])}</b></div>
          {tooltip?.(hover.id, hover.props)}
        </div>
      )}
      <div className="legend" aria-label={t('Legend')}>
        <div style={{ fontWeight: 600, marginBottom: 2 }}>{scale.title}</div>
        {scale.legend.map((l) => (
          <div className="row" key={l.label}><span className="sw" style={{ background: l.color }} /><span className="lbl">{l.label}</span></div>
        ))}
        <div className="row"><span className="sw nodata" style={{ backgroundColor: tokens.nodata }} />{t('No data — not zero')}</div>
        {note && <div className="small muted" style={{ marginTop: 4 }}>{note}</div>}
        <div className="small muted" style={{ marginTop: 4 }}>{t('Boundaries: OCHA COD-AB (Sudan). Not an endorsement of borders.')}</div>
      </div>
    </div>
  )
}
