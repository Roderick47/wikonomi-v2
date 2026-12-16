import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { HashRouter, NavLink, Navigate, Route, Routes, useLocation } from 'react-router'
import { House, Compass, Plus, GraduationCap, UserRound, ArrowRight, Store, Search,
  Bell, Tag, Package, BookOpen, X, MapPin, type LucideIcon } from 'lucide-react'
import '@fontsource-variable/space-grotesk'
import './theme.css'

type Destination = 'home' | 'product_list' | 'business_list' | 'add_price' | 'add_business' |
  'login' | 'profile' | 'my_prices' | 'notifications' | 'v3_shell'
const { urls, signedIn, market }: {
  urls: Record<Destination, string>; signedIn: boolean; market: string
} = JSON.parse(document.getElementById('wk-config')!.textContent!)
const tabs = [
  ['/', 'Home', House], ['/explore', 'Explore', Compass], ['/post', 'Post', Plus],
  ['/earn', 'Earn', GraduationCap], ['/profile', 'Profile', UserRound],
] as const

function Action({ icon: Icon, label, href }: { icon: LucideIcon; label: string; href: string }) {
  return <a className="card flex min-h-16 items-center gap-3 p-4 font-semibold hover:bg-lilac" href={href}>
    <Icon className="text-brand" aria-hidden />{label}<ArrowRight className="ml-auto" size={18} aria-hidden />
  </a>
}

function ProductSearch() {
  return <form action={urls.product_list} role="search" className="flex rounded-2xl bg-white p-1.5 text-ink ring-1 ring-slate-200">
    <input type="search" name="q" className="min-w-0 flex-1 rounded-xl px-3" aria-label="Search products" placeholder="Search products" required />
    <button className="rounded-xl bg-brand p-3 text-white" aria-label="Search"><Search size={20} /></button>
  </form>
}

function Home() {
  return <>
    <section className="rounded-3xl bg-brand p-6 text-white sm:p-9">
      {market && <p className="mb-3 flex items-center gap-1 text-sm"><MapPin size={16} /> Market · {market}</p>}
      <h1 className="mb-6 text-4xl font-bold tracking-tight sm:text-5xl">Find better prices.</h1>
      <ProductSearch />
    </section>
    <h2 className="mt-3 text-xl font-bold">Quick links</h2>
    <Action href={urls.business_list} label="Find a business" icon={Store} />
    <Action href="#/post" label="Share a price" icon={Tag} />
    <Action href="#/earn" label="Practise marketing" icon={GraduationCap} />
  </>
}

function Explore() {
  return <>
    <h1 className="text-3xl font-bold">Explore</h1>
    <ProductSearch />
    <Action href={urls.product_list} label="Browse products" icon={Package} />
    <Action href={urls.business_list} label="Browse businesses" icon={Store} />
  </>
}

function Post() {
  return <>
    <h1 className="text-3xl font-bold">What did you find?</h1>
    <p className="text-muted">Check the branch, pack size and date before posting. The form opens in classic Wikonomi.</p>
    <Action href={urls.add_price} label="Report a price" icon={Tag} />
    <Action href={urls.add_business} label="Add a business" icon={Store} />
  </>
}

function Earn() {
  const lesson = useRef<HTMLDialogElement>(null)
  const [answer, setAnswer] = useState<boolean>()
  return <>
    <h1 className="text-3xl font-bold">Earn</h1>
    <p className="text-muted">Learn how to promote products responsibly. Practice is open to everyone. Commissions are not active yet.</p>
    <button className="card flex items-center gap-3 p-5 text-left font-bold" onClick={() => lesson.current?.showModal()}>
      <BookOpen className="text-brand" /> Practise writing a price post <ArrowRight className="ml-auto" />
    </button>
    <dialog ref={lesson} aria-labelledby="lesson-title" onClose={() => setAnswer(undefined)}
      className="fixed inset-x-0 top-auto bottom-0 mx-auto max-h-[85dvh] w-full max-w-xl rounded-t-3xl p-6 pb-[calc(2rem+env(safe-area-inset-bottom))] text-ink backdrop:bg-slate-950/50">
      <div className="flex items-center justify-between gap-2">
        <h2 id="lesson-title" className="text-xl font-bold">Which post can you verify?</h2>
        <button aria-label="Close lesson" className="p-3" onClick={() => lesson.current?.close()}><X /></button>
      </div>
      <p className="my-4">You saw a 1 kg bag of rice for K7 at Market A today. You checked one store.</p>
      <button className="control w-full" onClick={() => setAnswer(false)}>Cheapest rice in town!</button>
      <button className="control my-3 w-full" onClick={() => setAnswer(true)}>Rice · 1 kg · K7 at Market A today</button>
      <p role="status">{answer === true ? 'Correct. Include the size, price, store and observation date.' :
        answer === false ? 'One store cannot establish the lowest price in town. Try again.' : ''}</p>
    </dialog>
  </>
}

function Profile() {
  return <>
    <h1 className="text-3xl font-bold">Profile</h1>
    {signedIn ? <>
      <Action href={urls.profile} label="My account" icon={UserRound} />
      <Action href={urls.my_prices} label="My prices" icon={Tag} />
      <Action href={urls.notifications} label="Notifications" icon={Bell} />
    </> : <Action href={urls.login + '?next=' + encodeURIComponent(urls.v3_shell + '#/profile')} label="Sign in" icon={UserRound} />}
  </>
}

function Shell() {
  const { pathname } = useLocation()
  const main = useRef<HTMLElement>(null)
  useEffect(() => {
    document.title = (tabs.find(([path]) => path === pathname)?.[1] ?? 'Home') + ' · Wikonomi'
    window.scrollTo(0, 0)
    main.current?.focus({ preventScroll: true })
  }, [pathname])
  return <div className="mx-auto max-w-2xl px-4 pb-[calc(7rem+env(safe-area-inset-bottom))] pt-[env(safe-area-inset-top)]">
    <header className="flex items-center justify-between gap-2 py-5">
      <NavLink to="/" className="wordmark text-3xl font-bold">wikonomi</NavLink>
      <a className="py-3 text-sm font-bold text-brand" href={urls.home}>Classic site</a>
    </header>
    <main ref={main} tabIndex={-1} className="outline-none">
      <div key={pathname} className="page-enter grid grid-cols-1 gap-4">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/explore" element={<Explore />} />
          <Route path="/post" element={<Post />} />
          <Route path="/earn" element={<Earn />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>
    </main>
    <nav aria-label="Main" className="fixed inset-x-0 bottom-0 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)]">
      <div className="mx-auto grid max-w-2xl grid-cols-5 py-2">
        {tabs.map(([path, label, Icon]) => <NavLink key={path} to={path} end
          className="flex flex-col items-center gap-1 rounded-xl py-1 text-xs font-bold text-muted aria-[current=page]:bg-lilac aria-[current=page]:text-brand">
          <Icon size={26} aria-hidden className={path === '/post' ? 'rounded-lg bg-brand p-0.5 text-white' : ''} />
          {label}
        </NavLink>)}
      </div>
    </nav>
  </div>
}

createRoot(document.getElementById('root')!).render(<HashRouter><Shell /></HashRouter>)
