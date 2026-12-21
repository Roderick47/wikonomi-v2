import L from 'leaflet'
import 'leaflet/dist/leaflet.css'
import { useEffect, useRef } from 'react'

type Coords = { latitude:number; longitude:number }
export default function LocationPicker({coords,choose}:{coords?:Coords; choose:(point:Coords)=>void}) {
  const node=useRef<HTMLDivElement>(null)
  const map=useRef<L.Map|null>(null)
  useEffect(()=>{
    const m=L.map(node.current!,{scrollWheelZoom:false}).setView([0,0],1)
    map.current=m
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
      maxZoom:19,attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    }).addTo(m)
    m.on('click',e=>{
      const point=e.latlng.wrap()
      choose({latitude:point.lat,longitude:point.lng})
    })
    return ()=>{m.remove();map.current=null}
  },[choose])
  useEffect(()=>{
    const m=map.current!
    if(!coords) return
    const point:L.LatLngTuple=[coords.latitude,coords.longitude]
    m.setView(point,Math.max(15,m.getZoom()))
    const dot=L.circleMarker(point,{radius:7,color:'white',fillColor:'#4b2798',fillOpacity:1}).addTo(m)
    return ()=>{dot.remove()}
  },[coords])
  return <div className="wk-map isolate h-64 rounded-xl" ref={node} aria-label="Tap the shop location"/>
}
