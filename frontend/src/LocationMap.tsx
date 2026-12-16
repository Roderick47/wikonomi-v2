import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import type { Pin } from './Discovery'

export default function LocationMap({pins, selected, select}: {
  pins: Pin[]; selected?: Pin; select: (pin: Pin) => void
}) {
  const element = useRef<HTMLDivElement>(null)
  const map = useRef<L.Map | null>(null)
  const [failed, fail] = useState(false)
  useEffect(() => {
    const instance = L.map(element.current!, {scrollWheelZoom: false})
    map.current = instance
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxZoom: 19,
    }).on('tileerror', () => fail(true)).addTo(instance)
    return () => { instance.remove(); map.current = null }
  }, [])
  useEffect(() => {
    const instance = map.current!
    const group = L.layerGroup().addTo(instance)
    for (const pin of pins) {
      L.circleMarker(pin.point, { radius: 9, color: 'white', fillColor: '#4b2798', fillOpacity: 1 })
        .on('click', () => select(pin)).addTo(group)
    }
    instance.fitBounds(pins.map(pin => pin.point), {padding:[20,20], maxZoom:15})
    return () => { group.remove() }
  }, [pins, select])
  useEffect(() => {
    if (!selected) return
    const link = document.createElement('a')
    link.textContent = selected.title
    link.href = selected.url
    const instance = map.current!
    instance.setView(selected.point, 16, {animate:false})
    L.popup().setLatLng(selected.point).setContent(link).openOn(instance)
    element.current?.scrollIntoView({block:'center'})
  }, [selected, pins])
  return <>
    <div ref={element} aria-label="Result locations" className="isolate h-72 rounded-2xl" />
    {failed && <p role="status">Some map tiles could not load. You can still use the list.</p>}
  </>
}
