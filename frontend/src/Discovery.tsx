import { ProductSearch } from './ProductSearch'
import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router'
import { MapPin, Map, BookOpen, Store, Tag } from 'lucide-react'

const LocationMap = lazy(() => import('./LocationMap'))
type Point = [number, number]
type Item = { id: number; title: string; url: string } & (
  { price: string; productId: number; businessId: number | null; point: Point | null; detail: string; date: string; stale: boolean } |
  { summary: string; detail: string } |
  { recorded:boolean; locations: { id:number; priceCount:number; recorded:boolean; name: string; address: string | null; point: Point | null }[] }
)
export type Pin = { id:number; point:Point; title:string; store?:number; branch?:string; address?:string; recorded?:boolean; priceCount?:number; url?:string }
export const postLink = (store:string, branch='') => '#/post?' + new URLSearchParams({store,branch})
const sections = {prices:Tag, businesses:Store, guides:BookOpen}

function usePage<T>(url:string) {
  const [data,set] = useState<{items:T[]; next:number|null}>({items:[],next:null})
  const [request,load] = useState({url})
  const [status,update] = useState('busy')
  useEffect(()=>{
    const controller = new AbortController()
    update('busy')
    fetch(request.url,{signal:controller.signal}).then(r=>{
      if (!r.ok) throw Error()
      return r.json()
    }).then(page=>{
      if(controller.signal.aborted) return
      set(prev=>({items:prev.items.concat(page.items),next:page.next}))
      update('ready')
    }).catch(()=>{if(!controller.signal.aborted) update('error')})
    return ()=>controller.abort()
  },[request])
  const more = status==='busy' ? <p role="status">Loading…</p> : status==='error' ?
    <button className="control" onClick={()=>load({...request})}>Could not load · Retry</button> : data.next ?
    <button className="control text-brand" onClick={()=>load({url:url+'&cursor='+data.next})}>Load more</button> : null
  return {items:data.items,more}
}

export function Discovery({endpoint}:{endpoint:string}) {
  const [params, change] = useSearchParams()
  const q = params.get('q') || ''
  const mode = Object.keys(sections).find(k=>k===params.get('mode')) || 'all'
  const show = mode!=='guides' && params.get('map')==='1'
  const empty = params.get('empty')==='1'
  const [selected,select] = useState<Pin & {query:string; mode:string}>()
  const search = (value:string,map=show,onlyEmpty=false)=>{
    select(undefined)
    change({mode:value,q,...(map && value!=='guides'?{map:'1'}:{}),...(onlyEmpty?{empty:'1'}:{})})
  }
  const mapURL = endpoint+'?'+new URLSearchParams({mode:mode==='prices'?'prices':'map',q,empty:empty?'1':'0'})
  return <>
    <div className="flex items-center justify-between">
      <h1 className="text-3xl font-bold">{mode==='guides'?'Guides':'Explore'}</h1>
      {mode!=='guides' && <button className="control flex items-center gap-2 font-bold text-brand" aria-expanded={show}
        onClick={()=>search(mode,!show)}><Map size={18}/>{show?'Hide map':'Show map'}</button>}
    </div>
    <ProductSearch mode={mode} query={q} map={show}/>
    <div className="flex gap-1 rounded-2xl bg-slate-200/60 p-1">
      {['all',...Object.keys(sections)].map(value=><button key={value} aria-pressed={mode===value}
        className="min-h-11 grow rounded-xl px-1 text-sm font-bold capitalize aria-pressed:bg-brand aria-pressed:text-white"
        onClick={()=>search(value)}>{value}</button>)}
    </div>
    {show && <>
      {mode!=='prices' && <label className="flex items-center gap-2 text-sm font-semibold">
        <input type="checkbox" className="size-5 accent-brand" checked={empty} onChange={()=>search(mode,true,!empty)}/>
        Map only branches needing a first price
      </label>}
      <MapResults key={mapURL} url={mapURL} prices={mode==='prices'} selected={selected?.query===q && selected.mode===mode?selected:undefined}/>
    </>}
    {Object.entries(sections).map(([kind,Icon])=>{
      if(mode!=='all' && mode!==kind) return null
      const url = endpoint+'?'+new URLSearchParams({mode:kind,q})
      return <section key={url+mode} className="grid grid-cols-1 gap-3">
        <div className="flex items-center justify-between">
          <h2 className="flex items-center gap-2 text-xl font-bold capitalize"><Icon size={20}/>{kind}</h2>
          {mode==='all' ? <button className="py-2 font-bold text-brand" onClick={()=>search(kind)}>See all →</button> :
            kind==='guides' ? <a className="text-brand font-bold" href="/guides/new/">+ Add guide</a> :
            kind==='businesses' ? <a className="text-brand font-bold" href="/add-business/">+ Add business</a> : null}
        </div>
        <Results url={url} preview={mode==='all'} locate={pin=>{
          change({mode:kind,q,map:'1'})
          select({...pin,query:q,mode:kind})
        }}/>
      </section>
    })}
  </>
}

function MapResults({url,prices,selected}:{url:string; prices:boolean; selected?:Pin}) {
  const {items,more} = usePage<Pin & {price?:string;detail?:string}>(url)
  const pins = useMemo(()=>{
    const rows = items.filter(row=>row.point).map(row=>prices?{...row,title:row.title+' · '+row.price,address:row.detail}:row)
    if(selected && !rows.some(row=>row.id===selected.id)) rows.push(selected)
    return rows
  },[items,prices,selected])
  return <div className="card grid gap-2 p-2 text-sm">
    {pins.length>0 ? <Suspense fallback={<p>Loading map…</p>}><LocationMap pins={pins} selected={selected}/></Suspense> :
      !more && <p className="p-2">No mapped locations for this search.</p>}
    <div className="flex flex-wrap items-center gap-3 px-2 py-1 text-muted">
      <span>{pins.length} mapped {prices?'prices':'branches'}</span>
      <div className="wk-key" aria-label="Price count">
        {!prices && <span><i aria-hidden="true"/>No prices</span>}
        <span><i className="wk-partial" aria-hidden="true"/>1–9 prices</span>
        <span><i className="wk-full" aria-hidden="true"/>10+ prices</span>
      </div>
    </div>
    {more}
  </div>
}

function Results({url,preview,locate}:{url:string; preview:boolean; locate:(pin:Pin)=>void}) {
  const {items,more} = usePage<Item>(url)
  return <>
    {!items.length && !more && <p className="text-muted">No matches here.</p>}
    {items.slice(0,preview?3:undefined).map(item=><article key={item.id} className="card grid gap-1 p-4 [overflow-wrap:anywhere]">
      {'summary' in item ? <>
        <a className="font-bold text-brand" href={item.url}>{item.title}</a>
        <p className="text-sm text-muted">{item.detail}</p>
        <p className="line-clamp-3">{item.summary}</p>
      </> : 'price' in item ? <>
        <a className="font-bold text-brand" href={'#/product/'+item.productId}>{item.title}</a>
        <a href={item.url} className="text-xl font-bold tabular-nums">{item.price} <span className="text-sm text-brand">View report →</span></a>
        {item.businessId?<a href={'#/store/'+item.businessId}>{item.detail}</a>:item.detail}
        <p className="text-sm text-muted">Reported {new Date(item.date).toLocaleDateString('en-GB')}{item.stale && ' · Check current price'}</p>
        {item.point && <button className="py-2 text-left text-brand" onClick={()=>locate({...item,point:item.point!,title:item.title+' · '+item.price,address:item.detail})}>Locate price</button>}
      </> : <>
        <a className="font-bold text-brand" href={'#/store/'+item.id}>{item.title}</a>
        {!item.recorded && <a className="text-positive font-semibold" href={postLink(item.title,item.locations.length===1?item.locations[0].name:'')}>Record the first price →</a>}
        {item.locations.map(loc=><div key={loc.id} className="flex items-center justify-between gap-2 text-sm">
          <span>{[loc.name,loc.address].filter(Boolean).join(' · ')}</span>
          {loc.point && <button className="flex min-h-11 items-center gap-1 font-bold text-brand"
            onClick={()=>locate({...loc,point:loc.point!,store:item.id,title:item.title,branch:loc.name,address:loc.address||''})}><MapPin size={16}/>Locate</button>}
        </div>)}
      </>}
    </article>)}
    {(!preview || !items.length) && more}
  </>
}
