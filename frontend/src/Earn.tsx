import { useEffect, useState } from 'react'
import { BookOpen, Link2, Store } from 'lucide-react'

type Lesson = { key:string; name:string; text:string; question:string; options:string[]; mission:string; done:boolean }
type Slot = { id:number; store:number; name:string; state:string; due:string; goal:number; count:number; renewal:boolean }
type Dashboard = {code:string|null; lessons:Lesson[]; xp:number; slots:Slot[]
  links:{name:string;link:string;visits:number}[]; records:{type:string;value:string}[]}
const config = JSON.parse(document.getElementById('wk-config')!.textContent!)
const signIn = config.urls.login + '?next=' + encodeURIComponent(config.urls.v3_shell + '#/earn')
const primary = 'rounded-xl bg-brand px-4 py-3 text-center font-bold text-white disabled:opacity-60'
const card = 'card grid grid-cols-1 gap-3 p-4 [overflow-wrap:anywhere]'

async function api(body?:Record<string,string>) {
  const response = await fetch('api/earn/', body ? {
    method:'POST', headers:{'X-CSRFToken':config.csrf}, body:new URLSearchParams(body),
  } : {})
  if (!response.headers.get('content-type')?.includes('application/json')) throw Error('Reload and try again.')
  const result = await response.json()
  if (!response.ok) throw Error(result.error || 'Request failed.')
  return result
}

function Share({link}:{link:string}) {
  const [label, set] = useState('Copy link')
  const url = new URL(link,location.origin).href
  return <div className="grid grid-cols-1 gap-2">
    <input aria-label="Personal referral link" readOnly className="control w-full" onFocus={e=>e.currentTarget.select()} value={url} />
    <div className="flex flex-wrap items-center gap-3 text-sm font-bold text-brand">
      <button className="control" onClick={async()=>{
        try {await navigator.clipboard.writeText(url); set('Copied')} catch {set('Select the link to copy')}
      }}>{label}</button>
      <a href={'https://wa.me/?text='+encodeURIComponent(url)} target="_blank" rel="noopener noreferrer">WhatsApp</a>
    </div>
  </div>
}

export function Promote({id,kind,onLink,availability}:{id:string;kind:string;availability?:string;onLink:(link:string)=>void}) {
  const [link,set] = useState('')
  const [message,say] = useState('')
  const [reserved,markReserved] = useState(false)
  const [busy,wait] = useState(false)
  async function act(action:string) {
    wait(true)
    try {
      const result = await api({id,kind,action})
      if (result.link) { set(result.link); onLink(result.link); say('Your link is ready.') }
      else {markReserved(true); say('Store reserved. Track your missions in Earn.')}
    } catch(e) {say((e as Error).message)} finally {wait(false)}
  }
  return <details className="card p-4">
    <summary className="cursor-pointer font-bold text-brand">Promote this {kind}</summary>
    {availability && <p className="mt-2 font-bold">Stewardship · {reserved?'Reserved':availability}</p>}
    <div className="mt-3 grid grid-cols-1 gap-3">
      <p className="text-sm">Anyone signed in can promote a listing, even if the store has a steward. Links track visits only.</p>
      {!config.signedIn ? <a href={signIn} className={primary}>Sign in to Earn</a> : <>
        {link ? <Share link={link}/> : <button className={primary} disabled={busy} onClick={()=>act('link')}>Create my link</button>}
        {kind==='store' && availability==='Open' && !reserved && <>
          <p className="text-sm">Optional stewardship trial · 14 days to document 20 products with photos and three promotions. Five pending stores maximum.</p>
          <button className="control" disabled={busy} onClick={()=>act('reserve')}>Reserve for 14 days</button>
        </>}
      </>}
      <p role="status">{message}</p>
      <a href="#/earn" className="font-bold text-brand">Open Earn</a>
    </div>
  </details>
}

function Reservation({slot,refresh}:{slot:Slot;refresh:()=>void}) {
  const [message,say] = useState('')
  const [busy,wait] = useState(false)
  async function act(action:string,evidence='') {
    if (action==='release' && !window.confirm('Release this store? You will lose your current position.')) return
    wait(true)
    try {await api({action,id:String(slot.id),evidence}); refresh()}
    catch(e){say((e as Error).message)} finally {wait(false)}
  }
  return <section className={card}>
    <a className="font-bold text-brand" href={'#/store/'+slot.store}>{slot.name} →</a>
    <p>{slot.state==='review' ? 'Under review' : slot.renewal ? 'Active · renew by' : 'Reserved until'} · {new Date(slot.due).toLocaleString()}</p>
    <progress className="w-full accent-brand" max={slot.goal} value={slot.count}/>
    <p>{slot.count} / {slot.goal} distinct products with photo evidence</p>
    {slot.state!=='review' && <form className="grid gap-3" onSubmit={e=>{
      e.preventDefault()
      act('submit',String(new FormData(e.currentTarget).get('evidence')))
    }}>
      <label>Document {slot.renewal?'one promotion':'three promotions'}. Give a date, channel and result per line. Leave out private details.
        <textarea className="control mt-2 w-full" name="evidence" rows={4} required maxLength={2000}/>
      </label>
      <button className={primary} disabled={busy||slot.count<slot.goal}>Request staff review</button>
    </form>}
    <p role="status">{message}</p>
    <button disabled={busy} className="text-sm text-red-800" onClick={()=>act('release')}>Release store</button>
  </section>
}

export function Earn() {
  const [data,set] = useState<Dashboard>()
  const [error,warn] = useState('')
  const [feedback,say] = useState<Record<string,string>>({})
  const [revision,refresh] = useState(0)
  useEffect(()=>{
    let active=true
    api().then(value=>{if(active){set(value);warn('')}}).catch(()=>{if(active)warn('Could not load Earn.')})
    return ()=>{active=false}
  },[revision])
  if(error) return <button className="control" onClick={()=>refresh(n=>n+1)}>{error} Retry</button>
  if(!data) return <p role="status">Loading academy…</p>
  const count=data.lessons.filter(l=>l.done).length
  async function answer(key:string,choice:number) {
    try {
      await api({action:'lesson',key,choice:String(choice)})
      say(prev=>({...prev,[key]:'Correct. Try the mission below.'}))
      set(prev=>prev && {...prev, lessons:prev.lessons.map(l=>l.key===key?{...l,done:true}:l)})
    } catch(e){say(prev=>({...prev,[key]:(e as Error).message}))}
  }
  return <>
    <h1 className="text-3xl font-bold">Earn</h1>
    <section className="grid grid-cols-1 gap-3 rounded-3xl bg-brand p-5 text-white">
      <h2 className="text-xl font-bold">{count===data.lessons.length?'Academy graduate':'Marketing academy'}</h2>
      <progress aria-label="Course completion" max={data.lessons.length} value={count} className="w-full accent-green-300"/>
      <p>{count} / {data.lessons.length} quizzes · {count*50} XP</p>
      {data.code ? <p className="break-all text-sm">{data.code}</p> : <a className="underline" href={signIn}>Sign in to save future progress</a>}
    </section>
    <p>Practice is free. XP and visits have no cash value. Commissions and payouts are inactive.</p>
    <h2 className="flex gap-2 text-xl font-bold"><BookOpen/> Learn by doing</h2>
    {data.lessons.map((l,i)=><details key={l.key} className="card p-4">
      <summary className="cursor-pointer font-bold">{l.done?'✓ ':''}{i+1}. {l.name}</summary>
      <div className="mt-3 grid gap-3">
        <p>{l.text}</p><strong>{l.question}</strong>
        {l.options.map((option,j)=><button key={j} disabled={l.done} className="control text-left" onClick={()=>answer(l.key,j)}>{option}</button>)}
        <p role="status">{feedback[l.key] || (l.done?'Quiz complete':'')}</p>
        <p className="rounded-xl bg-mint p-3 text-positive">{l.mission}</p>
      </div>
    </details>)}
    <h2 className="mt-3 flex gap-2 text-xl font-bold"><Link2/> My links</h2>
    <p>Choose Promote on a product or store to create a link. Repeat visits from the same session are limited.</p>
    <a className={primary} href="#/explore">Explore listings</a>
    {data.links.map(c=><section className={card} key={c.link}><strong>{c.name} · {c.visits} visits</strong><Share link={c.link}/></section>)}
    <h2 className="mt-3 flex gap-2 text-xl font-bold"><Store/> Stewardship</h2>
    <p>{data.slots.filter(s=>!s.renewal).length} / 5 pending reservations. Staff review your price reports and marketing evidence. Renew every 30 days with five products and one promotion.</p>
    <a className={primary} href="#/explore?mode=businesses">Find a store</a>
    {data.slots.map(slot=><Reservation key={slot.id} slot={slot} refresh={()=>refresh(n=>n+1)}/>)}
    <h2 className="text-xl font-bold">Commission records</h2>
    {!data.records.length && <p>No records yet.</p>}
    {data.records.map((r,i)=><p key={i}>{r.type} · {r.value} · Pilot only</p>)}
  </>
}
