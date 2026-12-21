import { useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import { coverage, mapGroups, nextSplit } from './mapGroups'
import 'leaflet/dist/leaflet.css'
import { postLink, type Pin } from './Discovery'

function details(pin:Pin) {
  const box = document.createElement('div')
  box.className='wk-popup'
  const heading=document.createElement('strong')
  heading.textContent=pin.title
  box.append(heading)
  const detail=document.createElement('span')
  detail.textContent=[pin.branch,pin.address].filter(Boolean).join(' · ')
  box.append(detail)
  const link=document.createElement('a')
  link.href=pin.url || '#/store/'+pin.store
  link.textContent=pin.store?'View business →':'View price →'
  box.append(link)
  if(pin.store){
    if(pin.priceCount!==undefined){
      const summary=document.createElement('span')
      summary.textContent=pin.priceCount===0?'No prices yet':pin.priceCount+' priced product'+(pin.priceCount===1?'':'s')
      box.append(summary)
    }
    const record=document.createElement('a')
    record.href=postLink(pin.title,pin.branch)
    record.textContent=pin.recorded?'Record a price':'+ Record first price'
    record.className='wk-record'
    box.append(record)
  }
  return box
}

export default function LocationMap({pins,selected}:{pins:Pin[];selected?:Pin}) {
  const element=useRef<HTMLDivElement>(null)
  const [failed,fail]=useState(false)
  useEffect(()=>{
    const map=L.map(element.current!,{scrollWheelZoom:false,zoomControl:false})
    L.control.zoom({position:'bottomright'}).addTo(map)
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{
      attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',maxZoom:19
    }).on('tileerror',()=>fail(true)).addTo(map)
    if(selected) {
      map.setView(selected.point,map.getMaxZoom())
      element.current?.scrollIntoView({block:'center'})
    } else map.fitBounds(pins.map(p=>p.point),{padding:[42,42],maxZoom:15})
    const layer=L.layerGroup().addTo(map)
    let expanded:Pin|undefined=selected
    function draw(open?:Pin) {
      layer.clearLayers()
      const zoom=map.getZoom()
      const groups=mapGroups(pins,p=>map.project(p.point,zoom))
      for(const {rows,radius} of groups){
        const first=rows[0]
        const center=map.latLngToLayerPoint(first.point)
        const active=rows.some(p=>p.id===expanded?.id)
        const split=nextSplit(radius,zoom,map.getMaxZoom())
        const spread=rows.length>1 && split===null && active
        const visible=spread?rows:[first]
        visible.forEach((pin,i)=>{
          const cluster=!spread && rows.length>1
          const ring=Math.floor((Math.sqrt(1+i)-1)/2)+1
          const start=4*ring*(ring-1)
          const angle=2*Math.PI*(i-start)/Math.min(8*ring,rows.length-start)-Math.PI/2
          const pos=spread?map.layerPointToLatLng(center.add([36*ring*Math.cos(angle),36*ring*Math.sin(angle)])):pin.point
          if(spread) L.polyline([first.point,pos],{interactive:false,color:'#624aa5',weight:1,opacity:0.6}).addTo(layer)
          const {count,percent}=coverage(cluster?rows:[pin])
          const prices=count+' price'+(count===1?'':'s')
          const label=cluster
            ? rows.length+' locations, '+prices+'. '+(split===null?'Expand':'Zoom in')
            : [pin.title,pin.branch,pin.store?prices:null].filter(Boolean).join(' · ')
          const badge=document.createElement('span')
          badge.style.setProperty('--wk-fill',percent+'%')
          if(cluster) badge.textContent=String(rows.length)
          const icon=L.divIcon({className:'wk-dot'+(spread?' wk-orbit':''),
            iconSize:[26,26],html:badge})
          const marker=L.marker(pos,{icon,title:label,riseOnHover:true,zIndexOffset:active?1000:0}).addTo(layer)
          marker.getElement()?.setAttribute('aria-label',label)
          if(cluster) marker.on('click',()=>{
            if(split!==null){
              map.setView(first.point,split,{animate:false})
              return
            }
            // An inseparable group can still be clicked from a national view.
            // Recenter at street level before laying out the individual dots.
            map.setView(first.point,map.getMaxZoom(),{animate:false})
            expanded=first
            draw()
          })
          else {
            marker.bindPopup(()=>details(pin),{maxWidth:215,offset:[0,-6],autoPanPadding:[20,22]})
            if(pin.id===open?.id) marker.openPopup()
          }
        })
      }
    }
    map.on('zoomend',()=>{expanded=undefined;draw()})
    map.on('click',()=>{if(expanded){expanded=undefined;draw()}})
    draw(selected)
    return ()=>{map.remove()}
  },[pins,selected])
  return <>
    <div ref={element} aria-label="Result locations" className="wk-map isolate h-80 rounded-xl" />
    {failed && <p role="status">Some map tiles could not load. You can still use the list.</p>}
  </>
}
