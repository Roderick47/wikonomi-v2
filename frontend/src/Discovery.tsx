import { ProductSearch } from './ProductSearch'
import { lazy, Suspense, useEffect, useMemo, useState } from 'react'
import { useSearchParams } from 'react-router'
import { MapPin } from 'lucide-react'

const LocationMap = lazy(() => import('./LocationMap'))
type Point = [number, number]
type Item = { id: number; title: string; url: string } & (
  { price: string; productId: number; businessId: number | null; point: Point | null; detail: string; date: string; stale: boolean } |
  { locations: { name: string; address: string | null; point: Point | null }[] }
)
type Page = { items: Item[]; next: number | null }
export type Pin = { id: number; title: string; point: Point; url: string }

function detailLink(item: Item) {
  return 'price' in item ? '#/product/' + item.productId : '#/store/' + item.id
}

function pinsFor(item: Item): Pin[] {
  const locations = 'price' in item ? [{ name: item.price, point: item.point }] : item.locations
  return locations.flatMap(({ name, point }) => point ? [{
    id: item.id, point, title: item.title + ' · ' + name, url: detailLink(item),
  }] : [])
}

export function Discovery({ endpoint }: { endpoint: string }) {
  const [params, change] = useSearchParams()
  const mode = params.get('mode') === 'businesses' ? 'businesses' : 'prices'
  const q = params.get('q') ?? ''
  const url = endpoint + '?' + new URLSearchParams({ mode, q })
  return <>
    <h1 className="text-3xl font-bold">Explore</h1>
    <div className="grid grid-cols-2 gap-2">
      {['prices', 'businesses'].map(value => <button key={value} aria-pressed={mode === value}
        className="control font-bold capitalize aria-pressed:bg-brand aria-pressed:text-white"
        onClick={() => change({mode: value, q})}>{value}</button>)}
    </div>
    <ProductSearch mode={mode} query={q} />
    <Results key={url} url={url} />
  </>
}

function Results({ url }: { url: string }) {
  const [data, setData] = useState<Page>({ items: [], next: null })
  const [request, load] = useState({ url })
  const [status, setStatus] = useState<'busy' | 'ready' | 'error'>('busy')
  const [show, toggle] = useState(false)
  const [selected, select] = useState<Pin>()
  const pins = useMemo(() => data.items.flatMap(pinsFor), [data])
  useEffect(() => {
    const controller = new AbortController()
    setStatus('busy')
    async function fetchPage() {
      try {
        const response = await fetch(request.url, {signal: controller.signal})
        if (!response.ok) throw Error()
        const page: Page = await response.json()
        if (controller.signal.aborted) return
        setData(prev => ({ items: prev.items.concat(page.items), next: page.next }))
        setStatus('ready')
      } catch {
        if (!controller.signal.aborted) setStatus('error')
      }
    }
    fetchPage()
    return () => controller.abort()
  }, [request])
  return <>
    {data.items.length > 0 && <>
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm">
        <span>{data.items.length} result{data.items.length !== 1 && 's'} · {pins.length} map location{pins.length !== 1 && 's'}</span>
        {!!pins.length && <button className="control font-bold text-brand" aria-expanded={show}
          onClick={() => toggle(!show)}>{show ? 'Hide map' : 'Show map'}</button>}
      </div>
      {show && <Suspense fallback={<p>Loading map…</p>}>
        <LocationMap pins={pins} selected={selected} select={select} />
      </Suspense>}
      <ul className="grid grid-cols-1 gap-3">
        {data.items.map(item => <li key={item.id} className="card p-4 [overflow-wrap:anywhere]">
          <a className="block font-bold text-brand hover:underline" href={detailLink(item)}>{item.title}</a>
          {'price' in item ? <>
            <a href={item.url} className="inline-block py-1 text-xl font-bold tabular-nums hover:underline">{item.price} <span className="text-sm text-brand">View report →</span></a>
            {item.businessId ? <a className="block text-brand" href={'#/store/' + item.businessId}>{item.detail}</a> : <p>{item.detail}</p>}
            <p className="text-sm text-muted">Reported {new Date(item.date).toLocaleDateString('en-GB')}
              {item.stale && ' · Check current price'}</p>
          </> : item.locations.map((loc,i) => <p key={i}>{[loc.name,loc.address].filter(Boolean).join(' · ')}</p>)}
          {pinsFor(item).map((pin,i) => <button key={i} className="flex min-h-11 items-center gap-1 text-left text-sm font-bold text-brand"
            onClick={() => { toggle(true); select(pin) }}><MapPin size={16} />Locate{!('price' in item) && ' ' + item.locations.filter(l => l.point)[i].name}</button>)}
        </li>)}
      </ul>
    </>}
    {status === 'busy' && <p role="status" className="card p-5 motion-safe:animate-pulse">Finding results…</p>}
    {status === 'error' && <button className="control" onClick={() => load({...request})}>Search failed · Retry</button>}
    {status === 'ready' && !data.items.length && <p role="status">No matches. Try a shorter search or clear the search field and submit again.</p>}
    {status === 'ready' && data.next && <button className="control" onClick={() => load({url: url + '&cursor=' + data.next})}>Load more</button>}
  </>
}
