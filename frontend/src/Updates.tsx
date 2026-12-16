import { useState, useEffect } from 'react'
import { Bell } from 'lucide-react'
import { offlineShell } from './Drafts'

const config=JSON.parse(document.getElementById('wk-config')!.textContent!)
type InstallEvent=Event & {prompt:()=>Promise<void>}
let deferred:InstallEvent|undefined
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault(); deferred=e as InstallEvent})
if ('serviceWorker' in navigator && !offlineShell) {
  navigator.serviceWorker.register('/v3/sw.js',{scope:'/v3/'}).catch(()=>console.warn('Offline support unavailable'))
}

export function Install() {
  const [hint,set]=useState('')
  const [installed,done]=useState(matchMedia('(display-mode: standalone)').matches)
  useEffect(()=>{
    const finish=()=>done(true)
    window.addEventListener('appinstalled',finish)
    return ()=>window.removeEventListener('appinstalled',finish)
  },[])
  if(installed) return null
  return <div className="grid gap-2">
    <button className="control font-bold text-brand" onClick={async()=>{
      if(deferred) {
        const event=deferred
        deferred=undefined
        try {await event.prompt();return} catch { /* show manual instructions */ }
      }
      set('Open your browser menu and choose Install app or Add to Home screen. On iPhone, use Safari → Share → Add to Home Screen.')
    }}>Install Wikonomi</button>
    {hint && <p role="status" className="text-sm">{hint}</p>}
  </div>
}

type Feed={unread:number;key:string;items:{id:number;message:string;date:string;read:boolean;earn:boolean}[]}
async function alerts(action?:string, fields:Record<string,string>={}) {
  const response=await fetch(action?'api/alerts/':'api/alerts/?summary=1',action?{method:'POST',headers:{'X-CSRFToken':config.csrf},body:new URLSearchParams({action,...fields})}:{})
  if(!response.ok) throw Error('Unable to update notifications.')
  return await response.json() as Feed
}
export function AlertBell() {
  const [count,set]=useState(0)
  useEffect(()=>{
    if(!config.signedIn) return
    let last = 0
    const refresh=()=>{
      if(document.hidden || !navigator.onLine || Date.now()-last<15000) return
      last=Date.now()
      alerts().then(feed=>set(feed.unread)).catch(()=>{})
    }
    const read=(event:Event)=>set((event as CustomEvent<number>).detail)
    refresh()
    const timer=setInterval(refresh,120000)
    window.addEventListener('wk-read',read)
    window.addEventListener('focus',refresh)
    return ()=>{clearInterval(timer);window.removeEventListener('wk-read',read);window.removeEventListener('focus',refresh)}
  },[])
  return config.signedIn ? <a href="#/notifications" aria-label={'Notifications, '+count+' unread'} className="relative ml-auto p-2 text-brand">
    <Bell size={24}/>{count>0 && <span className="absolute right-0 top-0 rounded-full bg-brand px-1 text-xs text-white">{count>99?'99+':count}</span>}
  </a> : null
}

export function Inbox() {
  const [feed,set]=useState<Feed>()
  const [error,warn]=useState('')
  const [enabled,enable]=useState(false)
  async function update(action:string,fields:Record<string,string>={}) {
    try {
      const feed=await alerts(action,fields)
      set(feed)
      window.dispatchEvent(new CustomEvent('wk-read',{detail:feed.unread}))
      warn('')
    } catch {warn('Cannot load updates. Check your connection and sign-in.')}
  }
  useEffect(()=>{
    if(config.signedIn) update('refresh')
    if('PushManager' in window && 'serviceWorker' in navigator)
      navigator.serviceWorker.getRegistration().then(reg=>reg?.pushManager.getSubscription()).then(s=>enable(!!s)).catch(()=>{})
  },[])
  async function push() {
    try {
      if(!enabled && await Notification.requestPermission()!=='granted') return warn('Notifications are blocked in browser settings.')
      const reg=await navigator.serviceWorker.getRegistration()
      if(!reg?.active) return warn('Offline support is not ready. Try again after reloading.')
      const existing=await reg.pushManager.getSubscription()
      if(existing && enabled){
        await alerts('unsubscribe',{endpoint:existing.endpoint})
        await existing.unsubscribe()
        enable(false)
      } else {
        const sub=existing || await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:feed!.key})
        try {await alerts('subscribe',{endpoint:sub.endpoint})}
        catch(e) {if(!existing) await sub.unsubscribe();throw e}
        enable(true)
      }
      warn('')
    } catch {warn('Push unavailable on this device. Your inbox still works.')}
  }
  if(!config.signedIn) return <a href={config.urls.login}>Sign in to view notifications</a>
  return <>
    <h1 className="text-3xl font-bold">Notifications</h1>
    <button className="control" onClick={()=>update('refresh')}>Refresh</button>
    {(feed?.key || enabled) && 'PushManager' in window && <button className="control" onClick={push}>{enabled?'Disable':'Enable'} device notifications</button>}
    {error && <p role="alert">{error}</p>}
    {feed?.items.length===0 && <p>No updates yet.</p>}
    {feed?.items.map(item=><article className="card grid gap-2 p-4 [overflow-wrap:anywhere]" key={item.id}>
      <p className={item.read?'text-muted':'font-bold'}>{item.message}</p>
      <time className="text-sm text-muted">{new Date(item.date).toLocaleString()}</time>
      {item.earn && <a href="#/earn" className="font-bold text-brand">Open Earn</a>}
      {!item.read && <button className="control" onClick={()=>update('read',{id:String(item.id)})}>Mark read</button>}
    </article>)}
    <a className="text-brand" href={config.urls.notifications}>All notifications</a>
  </>
}
