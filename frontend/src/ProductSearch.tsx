import { useNavigate } from 'react-router'
import { Search } from 'lucide-react'

export function ProductSearch({ query = '', mode = 'prices' }) {
  const navigate = useNavigate()
  const label = mode === 'prices' ? 'Search products or stores' : 'Store, branch or address'
  return <form key={query} role="search" onSubmit={event => {
    event.preventDefault()
    const q = String(new FormData(event.currentTarget).get('q')).trim()
    navigate('/explore?' + new URLSearchParams({ mode, q }))
  }} className="flex rounded-2xl bg-white p-1.5 text-ink ring-1 ring-slate-200">
    <input type="search" name="q" maxLength={120} defaultValue={query} className="min-w-0 flex-1 rounded-xl px-3" aria-label={label} placeholder={label} />
    <button className="rounded-xl bg-brand p-3 text-white" aria-label="Search"><Search size={20} /></button>
  </form>
}

