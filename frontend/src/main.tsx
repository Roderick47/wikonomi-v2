import { useState } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/space-grotesk'
import './theme.css'
import { compare, kina } from './prices'
import { PriceCard } from './PriceCard'

const stores = [
  { store: 'Market A', suburb: 'Boroko', observed: '2026-12-12' },
  { store: 'Market B', suburb: 'Gordons', observed: '2026-12-14' },
  { store: 'Market C', suburb: 'Waigani', observed: '2026-12-13' },
]
const products = [
  { name: 'White rice', pack: '1 kg', prices: [680, 740, 710] },
  { name: 'Cooking oil', pack: '1 L', prices: [1290, 1180, 1250] },
  { name: 'Flour', pack: '1 kg', prices: [560, 540, 510] },
]

function Preview() {
  const [product, select] = useState(products[0])
  const [query, search] = useState('')
  const [sort, setSort] = useState('price')
  const offers = compare(stores.map((store, i) => ({ ...store, toea: product.prices[i] })), query, sort === 'recent')
  const prices = offers.map(row => row.toea)
  const low = Math.min(...prices)
  const difference = Math.max(...prices) - low

  return <main className="mx-auto max-w-3xl px-4 pb-12 sm:px-8">
    <header className="flex items-center justify-between gap-2 py-5">
      <span className="wordmark text-3xl font-bold">wikonomi</span>
      <span className="rounded-full bg-lilac px-3 py-1 text-xs font-bold text-brand">Preview · Sample data</span>
    </header>
    <section className="rounded-3xl bg-brand p-6 text-white sm:p-9">
      <p className="text-sm font-semibold text-purple-100">Port Moresby · PNG</p>
      <h1 className="mt-2 text-4xl font-bold tracking-tight sm:text-5xl">Compare prices</h1>
      <div className="mt-6 flex flex-wrap gap-2" role="group" aria-label="Product">
        {products.map(item => <button key={item.name} aria-pressed={item === product}
          className="min-h-11 rounded-full border border-white/60 px-4 text-sm font-bold focus-visible:outline-white aria-pressed:bg-white aria-pressed:text-brand"
          onClick={() => select(item)}>{item.name}</button>)}
      </div>
    </section>
    <div className="my-6 grid gap-3 sm:grid-cols-[1fr_auto]">
      <input className="control min-w-0" aria-label="Filter by store or suburb" type="search"
        placeholder="Filter by store or suburb" value={query} onChange={e => search(e.target.value)} />
      <select className="control" aria-label="Sort prices" value={sort} onChange={e => setSort(e.target.value)}>
        <option value="price">Lowest price first</option>
        <option value="recent">Newest report first</option>
      </select>
    </div>
    <div aria-live="polite" className="mb-4">
      <h2 className="text-2xl font-bold">{product.name} · {product.pack}</h2>
      <p className="text-sm text-muted">{offers.length === 0 ? 'No matching stores' :
        offers.length === 1 ? '1 store' : offers.length + ' stores · ' + kina(difference) + ' between highest and lowest'}</p>
    </div>
    <ul className="grid gap-3">
      {offers.map(offer => <PriceCard key={offer.store} offer={offer} lowest={difference > 0 && offer.toea === low} />)}
    </ul>
    {!offers.length && <button className="control font-bold text-brand" onClick={() => search('')}>Clear filter</button>}
  </main>
}

createRoot(document.getElementById('root')!).render(<Preview />)
