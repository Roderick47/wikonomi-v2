import { useEffect, useState } from 'react'

type Tools = {links:Record<string,string>; destination:string; countries:[string,string][]}

export function ToolsPage({csrf,market}:{csrf:string;market:string}) {
  const [data,set]=useState<Tools>()
  const [error,fail]=useState(false)
  useEffect(()=>{
    const controller=new AbortController()
    fetch('api/tools/',{signal:controller.signal}).then(r=>{
      if(!r.ok) throw Error()
      return r.json()
    }).then(set).catch(()=>{if(!controller.signal.aborted)fail(true)})
    return ()=>controller.abort()
  },[])
  if(error) return <a className="control" href="/?classic=1">Tools unavailable · Open classic</a>
  if(!data) return <p role="status">Loading tools…</p>
  return <>
    <h1 className="text-3xl font-bold">More tools</h1>
    <form method="post" action={data.destination} className="card grid grid-cols-1 gap-3 p-4">
      <input type="hidden" name="csrfmiddlewaretoken" value={csrf}/>
      <input type="hidden" name="next" value="/v3/"/>
      <label>Shopping country
        <select className="control mt-2 w-full" name="country" defaultValue={market}>
          <option value="AUTO">Detect automatically</option>
          {data.countries.map(([code,name])=><option key={code} value={code}>{name}</option>)}
        </select>
      </label>
      <button className="control text-brand">Update country</button>
    </form>
    <p className="text-sm text-muted">These tools open in classic Wikonomi.</p>
    {Object.entries(data.links).map(([label,url])=>
      <a key={label} href={url} className="card p-4 font-bold text-brand">{label}</a>)}
  </>
}
