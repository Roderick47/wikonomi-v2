import { offlineShell, useDrafts } from './Drafts'
import { Promote } from './Earn'
import { useEffect, useState, useRef, type FormEvent } from 'react'
import { useParams, useSearchParams } from 'react-router'

type Report = {
  id: number; title: string; productId: number; businessId: number | null; business: string; branch: string
  detail: string; image: string | null; price: string; date: string; stale: boolean; url: string
}
type Listing = {
  availability?: string
  title: string; description: string; image: string | null; url: string; more: boolean
  locations: { name: string; address: string | null }[]; items: Report[]
}
const primary = 'block rounded-xl bg-brand p-3 text-center font-bold text-white'
const post = (product = '', store = '', branch = '') => '#/post?' + new URLSearchParams({product, store, branch})

export function Catalogue({kind}: {kind: 'store' | 'product'}) {
  const {id} = useParams()
  const [promo,setPromo] = useState<{url:string;link:string}>()
  const [params, change] = useSearchParams()
  const page = Number(params.get('page') || 1)
  const q = params.get('q') || ''
  const [state, set] = useState<{url: string; listing?: Listing; error?: string}>()
  const [retry, reload] = useState(0)
  const store = kind === 'store'
  const url = 'api/' + kind + '/' + id + '/?' + new URLSearchParams({page: String(page), q})
  useEffect(() => {
    const abort = new AbortController()
    window.scrollTo(0, 0)
    set({url})
    async function fetchListing() {
      try {
        if (!id || !/^\d+$/.test(id)) throw Error()
        const res = await fetch(url, {signal:abort.signal})
        if (res.status === 404) return set({url, error:'Listing unavailable in this market.'})
        if (!res.ok) throw Error()
        const listing: Listing = await res.json()
        if (!abort.signal.aborted) {
          document.title = listing.title + ' · Wikonomi'
          set({url, listing})
        }
      } catch {
        if (!abort.signal.aborted) set({url, error:'Could not load this listing.'})
      }
    }
    fetchListing()
    return () => abort.abort()
  }, [url, retry, id])
  if (state?.url !== url || (!state.error && !state.listing)) return <p role="status">Loading listing…</p>
  if (!state.listing) return <><p role="alert">{state.error}</p><button className="control" onClick={() => reload(retry+1)}>Retry</button></>
  const data = state.listing
  return <>
    <section className="card grid gap-3 p-5 [overflow-wrap:anywhere]">
      {data.image && <img className="h-32 w-full object-contain" src={data.image} alt="" />}
      <p className="text-sm font-bold text-brand">{store ? 'Storefront' : 'Product'}</p>
      <h1 className="text-3xl font-bold">{data.title}</h1>
      {data.description && <p>{data.description}</p>}
      {data.locations.length > 0 && <details><summary className="cursor-pointer font-bold">Branches ({data.locations.length})</summary>
        {data.locations.map((l,i) => <p key={i}>{[l.name,l.address].filter(Boolean).join(' · ')}</p>)}
      </details>}
      <a className={primary} href={store ? post('', data.title) : post(data.title)}>Report a price</a>
      <a className="text-center text-sm text-brand underline" href={data.url}>Open public page</a>
    </section>
    <Promote key={url} kind={kind} availability={data.availability} id={id!} onLink={link=>setPromo({url,link})} />
    {store && <Flyer key={url} data={promo?.url===url ? {...data,url:promo.link} : data} />}
    <h2 className="text-xl font-bold">{store ? 'Shop catalogue' : 'Compare stores'}</h2>
    <p className="text-sm text-muted">Latest reports by store, branch and currency. Check dates and availability.</p>
    {store && <form className="flex gap-2" key={q} onSubmit={e => {
      e.preventDefault()
      change({q: String(new FormData(e.currentTarget).get('q')).trim()})
    }}>
      <input className="control min-w-0 flex-1" defaultValue={q} name="q" maxLength={120} aria-label="Search catalogue" placeholder="Search catalogue" type="search" />
      <button className="control">Find</button>
    </form>}
    {!data.items.length && <p>No matching reports.</p>}
    {data.items.map(r => <article key={r.id} className="card grid gap-2 p-4 [overflow-wrap:anywhere]">
      {r.image && <img src={r.image} loading="lazy" alt="" className="h-20 w-20 object-contain" />}
      {store && <a className="font-bold text-brand" href={'#/product/' + r.productId}>{r.title}</a>}
      {!store && r.businessId ? <a className="font-bold text-brand" href={'#/store/' + r.businessId}>{r.detail}</a> : <p>{r.detail || 'Store unspecified'}</p>}
      <a href={r.url} className="text-xl font-bold tabular-nums">{r.price}</a>
      <p className="text-sm text-muted">Reported {new Date(r.date).toLocaleDateString('en-GB')}{r.stale && ' · Verify before buying'}</p>
      <a className="py-2 font-semibold text-brand" href={post(r.title,r.business,r.branch)}>Report a new price</a>
    </article>)}
    <div className="flex justify-between">
      {page > 1 && <button className="control" onClick={() => change({q,page:String(page-1)})}>Previous</button>}
      {data.more && <button className="control" onClick={() => change({q,page:String(page+1)})}>Next</button>}
    </div>
  </>
}

type FormProps = {csrf:string; currency:string; classic:string; business:string}
export function PriceForm({csrf,currency,classic,business}: FormProps) {
  const [params] = useSearchParams()
  const [busy, pending] = useState(false)
  const [error, warn] = useState('')
  const [result, saved] = useState<{url:string; productId:number}>()
  const [coords, locate] = useState<Pick<GeolocationCoordinates,'latitude'|'longitude'>>()
  const drafts = useDrafts()
  const form = useRef<HTMLFormElement>(null)
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    if (busy || offlineShell || !drafts.online || drafts.saving) return
    const body = new FormData(e.currentTarget)
    if (drafts.active) body.set('draft_token',drafts.active.token)
    if (!body.getAll('photos').some(f => f instanceof File && f.name)) body.delete('photos')
    pending(true)
    warn('')
    try {
      const res = await fetch('api/prices/', {method:'POST', headers:{'X-CSRFToken':csrf}, body})
      if (res.status === 403) return warn('Session expired. Reload before submitting.')
      if (res.status !== 201 && res.status !== 400 && res.status !== 409) throw Error()
      const data = await res.json()
      if (res.ok) {
        if (drafts.active) {
          try { await drafts.discard(drafts.active.token); drafts.status('') }
          catch { drafts.status('Submitted. Remove the saved draft manually.') }
        }
        saved(data)
      }
      else warn(data.error)
    } catch {
      warn('Save could not be confirmed. Check recent reports before retrying.')
    } finally { pending(false) }
  }
  if (result) return <>
    <h1 className="text-3xl font-bold" role="status">Price saved</h1>
    <a className={primary} href={'#/product/' + result.productId}>Compare stores</a>
    <a className="text-brand" href={result.url}>View report</a>
    <button className="control" onClick={() => {saved(undefined); locate(undefined)}}>Post another price</button>
  </>
  return <>
    <h1 className="text-3xl font-bold">Report a price</h1>
    {(offlineShell || !drafts.online) && <p className="card p-4" role="status">
      {drafts.online ? 'Reconnect to your account to submit.' : 'Offline. Save a draft and send it when connected.'}
      {offlineShell && <button className="control mt-2 w-full" onClick={()=>{location.hash='/post';location.reload()}}>Reconnect</button>}
    </p>}
    {!!drafts.list.length && <details className="card p-4">
      <summary className="cursor-pointer font-bold">Device drafts ({drafts.list.length})</summary>
      {drafts.list.map(d=><div className="my-3 border-t pt-3 [overflow-wrap:anywhere]" key={d.token}>
        <p>{d.values.product_name || 'Untitled'} · {d.market} · {d.photos.length} photos</p>
        <p className="text-sm text-muted">{new Date(d.updated).toLocaleString()}</p>
        <button className="control mr-2" type="button" disabled={busy || drafts.saving} onClick={()=>{
          if(form.current && drafts.restore(form.current,d)){
            locate(d.latitude!==undefined && d.longitude!==undefined ? {latitude:d.latitude,longitude:d.longitude} : undefined)
            warn('')
          }
        }}>Restore</button>
        <button className="control" type="button" disabled={busy || drafts.saving} onClick={()=>{
          if(confirm('Delete this local draft?')) drafts.discard(d.token).then(()=>drafts.status('Draft deleted.')).catch(()=>drafts.status('Could not delete draft.'))
        }}>Delete</button>
      </div>)}
    </details>}
    <form ref={form} className="card grid grid-cols-1 gap-4 p-4" onSubmit={submit}>
      <label>Product and pack size<input className="control mt-1 w-full" name="product_name" defaultValue={params.get('product') || ''} maxLength={255} required /></label>
      <label>Store<input className="control mt-1 w-full" name="business_name" defaultValue={params.get('store') || ''} maxLength={255} required /></label>
      <label>Price ({currency})<input className="control mt-1 w-full" type="number" step="0.01" min="0.01" max="9999999999.99" inputMode="decimal" name="price" required /></label>
      <input type="hidden" name="currency" value={currency} />
      <label>Branch (optional)<input className="control mt-1 w-full" name="business_location" defaultValue={params.get('branch') || ''} maxLength={255} /></label>
      <label>Notes (optional)<textarea className="control mt-1 w-full" name="notes" /></label>
      <label>Photos (optional, up to 5, 10 MB each)<input className="mt-2 w-full text-sm" type="file" name="photos" multiple accept="image/jpeg,image/png,image/webp" /></label>
      <p className="text-sm text-muted">Stores with a saved location use it automatically. For a new location, share GPS only at the shop. Its position will be public.</p>
      {coords ? <>
        <input type="hidden" name="latitude" value={coords.latitude} />
        <input type="hidden" name="longitude" value={coords.longitude} />
        <button type="button" className="control" onClick={() => locate(undefined)}>Remove location</button>
      </> : <button type="button" className="control" onClick={() => {
        const unavailable = () => warn('GPS unavailable. Use the full form to set a location manually.')
        if (!navigator.geolocation) return unavailable()
        navigator.geolocation.getCurrentPosition(p => {locate(p.coords); warn('')}, unavailable, {timeout:10000})
      }}>Use my location</button>}
      {error && <p role="alert" className="text-red-800">{error}</p>}
      <p className="text-sm text-muted">Drafts include photos and any GPS location. Anyone using this browser can see them, even after sign-out. Save only on a private device.</p>
      <button type="button" className="control" disabled={busy||drafts.saving} onClick={()=>form.current && drafts.save(form.current)}>
        {drafts.saving?'Saving draft…':drafts.active?'Update draft':'Save draft'}
      </button>
      {drafts.active && <button type="button" className="control" disabled={busy||drafts.saving} onClick={()=>{
        if(form.current && confirm('Start another draft? Unsaved changes will be lost.')){
          drafts.startNew(form.current)
          locate(undefined)
          warn('')
        }
      }}>Start another draft</button>}
      <p role="status">{drafts.message}</p>
      <button className={primary} disabled={busy || drafts.saving || !drafts.online || offlineShell}>{busy ? 'Saving…' : 'Save price'}</button>
    </form>
    {!offlineShell && <><a href={classic} className="text-brand">Open full form</a>
    <a href={business} className="text-brand">Add a business</a></> }
  </>
}

function Flyer({ data }: { data: Listing }) {
  const [chosen, choose] = useState<number[]>([])
  const recent = data.items.filter(r => {
    const age = Date.now() - Date.parse(r.date)
    return !r.stale && age >= 0 && age <= 30 * 86400000
  })
  if (!recent.length) return null
  const rows = recent.filter(r => chosen.includes(r.id))
  const url = new URL(data.url, location.origin)
  const date = (r: Report) => new Date(r.date).toLocaleDateString('en-GB')
  const caption = [data.title + ' · Community prices',
    ...rows.map(r => [r.title, r.branch, r.price, date(r)].filter(Boolean).join(' · ')),
    'Check price and stock in store.', url.href].join('\n')

  function download() {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = 1080
    const ctx = canvas.getContext('2d')!
    ctx.fillStyle = '#162235'
    ctx.fillRect(0, 0, 1080, 1080)
    function line(value: string, y: number, size: number, color = 'white') {
      ctx.fillStyle = color
      ctx.font = 'bold ' + size + 'px sans-serif'
      ctx.fillText(value, 64, y, 952)
    }
    line('wikonomi   /   COMMUNITY PRICES', 95, 38, '#66d17e')
    line(data.title, 192, 70)
    rows.forEach((r,i) => {
      const y = 298 + 200*i
      line(r.title, y, 46)
      line([r.branch, date(r)].filter(Boolean).join(' · '), y+52, 32, '#cddaf0')
      line(r.price, y+119, 54, '#66d17e')
    })
    line('Check price and stock in store.', 943, 36)
    line(url.host + url.pathname, 1005, 36, '#4db8ff')
    const link = document.createElement('a')
    link.href = canvas.toDataURL()
    link.download = 'wikonomi-prices.png'
    link.click()
  }

  return <details className="card p-4 [overflow-wrap:anywhere]">
    <summary className="cursor-pointer font-bold text-brand">Create a price flyer</summary>
    <p className="my-3 text-sm">Select up to three reports from the last 30 days on this page. Check the dates before sharing.</p>
    {recent.map(r => <label key={r.id} className="flex items-center gap-3 py-2">
      <input type="checkbox" checked={chosen.includes(r.id)} disabled={chosen.length >= 3 && !chosen.includes(r.id)}
        onChange={e => choose(e.target.checked ? [...chosen,r.id] : chosen.filter(id => id !== r.id))} />
      {[r.title,r.branch,r.price,date(r)].filter(Boolean).join(' · ')}
    </label>)}
    {!!rows.length && <>
      <textarea className="control my-3 w-full" aria-label="Caption" rows={5} value={caption} readOnly />
      <button className={primary + ' w-full'} onClick={download}>Save PNG</button>
      <a className="mt-3 block text-center font-bold text-brand" target="_blank" rel="noopener noreferrer"
        href={'https://wa.me/?text=' + encodeURIComponent(caption)}>Open caption in WhatsApp</a>
    </>}
  </details>
}
