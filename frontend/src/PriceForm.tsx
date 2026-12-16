import { offlineShell, useDrafts } from './Drafts'
import { useState, useRef, type FormEvent } from 'react'
import { useSearchParams } from 'react-router'

const primary = 'block rounded-xl bg-brand p-3 text-center font-bold text-white'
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

