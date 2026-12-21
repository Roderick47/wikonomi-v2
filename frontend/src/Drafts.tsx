import { useEffect, useState } from 'react'

const config = JSON.parse(document.getElementById('wk-config')!.textContent!)
export const offlineShell = Boolean(config.offline)
const fields = ['product_name','business_name','price','business_location','notes','tags','category','subcategory']
type Draft = {token:string; updated:number; market:string; currency:string; photos:File[]
  values:Record<string,string>; latitude?:number; longitude?:number}

function marketInfo() {
  if (!offlineShell) return {market:config.market, currency:config.currency}
  try {return JSON.parse(localStorage.getItem('wk-last-market') || '{}')} catch {return {}}
}
export const market = marketInfo()
if (!offlineShell) {
  try {localStorage.setItem('wk-last-market',JSON.stringify(market))} catch { /* optional */ }
}

function db<T>(action:(s:IDBObjectStore)=>IDBRequest<T>):Promise<T> {
  return new Promise((resolve,reject)=>{
    const open = indexedDB.open('wikonomi-drafts',1)
    open.onupgradeneeded=()=>open.result.createObjectStore('drafts',{keyPath:'token'})
    open.onerror=()=>reject(open.error)
    open.onsuccess=()=>{
      const database=open.result
      const tx=database.transaction('drafts','readwrite')
      const request=action(tx.objectStore('drafts'))
      tx.oncomplete=()=>{database.close(); resolve(request.result)}
      tx.onabort=()=>{database.close(); reject(tx.error)}
    }
  })
}

export function useDrafts() {
  const [list,setList]=useState<Draft[]>([])
  const [message,status]=useState('')
  const [active,choose]=useState<Draft>()
  const [online,connected]=useState(navigator.onLine)
  const [saving,wait]=useState(false)
  const [revision,revise]=useState(0)
  const refresh=()=>revise(n=>n+1)
  useEffect(()=>{
    const update=()=>connected(navigator.onLine)
    window.addEventListener('online',update)
    window.addEventListener('offline',update)
    return ()=>{window.removeEventListener('online',update);window.removeEventListener('offline',update)}
  },[])
  useEffect(()=>{
    db<Draft[]>(s=>s.getAll()).then(rows=>setList(rows.sort((a,b)=>b.updated-a.updated)))
      .catch(()=>status('Device storage unavailable. Keep this form open.'))
  },[revision])
  async function save(form:HTMLFormElement) {
    if(saving) return
    const body=new FormData(form)
    const photos=body.getAll('photos').filter((f): f is File=>f instanceof File && !!f.name)
    if(photos.length>5 || photos.some(f=>f.size>10485760)) return status('Choose up to five photos of 10 MB each.')
    wait(true)
    try {
      const draft:Draft={token:active?.token || crypto.randomUUID(),updated:Date.now(),
        market:market.market || '',currency:market.currency || '',photos,
        values:Object.fromEntries(fields.map(name=>[name,String(body.get(name)||'')])),
        ...(body.has('latitude')?{latitude:Number(body.get('latitude')),longitude:Number(body.get('longitude'))}:{})}
      await db(s=>s.put(draft))
      choose(draft)
      status('Saved on this device. Review before sending.')
      refresh()
    } catch {status('Draft could not be saved. Check available storage.')}
    finally {wait(false)}
  }
  async function discard(token:string) {
    await db(s=>s.delete(token))
    if(active?.token===token) choose(undefined)
    refresh()
  }
  function restore(form:HTMLFormElement,d:Draft) {
    if(d.market && (market.market!==d.market || market.currency!==d.currency)) return status('Switch to the saved market before restoring.')
    if(!window.confirm('Replace the current form with this saved draft?')) return
    try {
      const files=new DataTransfer()
      d.photos.forEach(f=>files.items.add(f))
      const input=form.elements.namedItem('photos') as HTMLInputElement
      input.files=files.files
      for(const name of fields.filter(f=>f!=='category' && f!=='subcategory')) (form.elements.namedItem(name) as HTMLInputElement).value=d.values[name] || ''
      choose(d)
      status('Draft restored. Confirm the store, date, location and price before submitting.')
      return true
    } catch {status('This browser cannot restore the files. Your draft is still saved.')}
  }
  function startNew(form:HTMLFormElement) {
    form.reset()
    for (const name of fields) (form.elements.namedItem(name) as HTMLInputElement).value=''
    choose(undefined)
    status('Previous draft kept on this device.')
  }
  return {list,active,online,message,save,saving,restore,discard,status,startNew}
}
