import { AlertBell, Inbox, Install } from './Updates'
import { offlineShell, market as lastMarket } from './Drafts'
import { lazy, Suspense, Component, type ReactNode } from 'react'
import { useEffect, useRef } from 'react'
import { createRoot } from 'react-dom/client'
import { HashRouter, NavLink, Navigate, Route, Routes, useLocation } from 'react-router'
import { House, Compass, Plus, GraduationCap, UserRound, ArrowRight, Store, Grid2X2,
  Bell, Tag, MapPin, type LucideIcon } from 'lucide-react'
import './theme.css'
import { PriceForm } from './PriceForm'
import { ProductSearch } from './ProductSearch'

const ToolsPage = lazy(() => import('./Tools').then(m => ({default:m.ToolsPage})))
const Discovery = lazy(() => import('./Discovery').then(m => ({default:m.Discovery})))
const Catalogue = lazy(() => import('./Commerce').then(m => ({default:m.Catalogue})))
const Earn = lazy(() => import('./Earn').then(m => ({default:m.Earn})))

class RouteBoundary extends Component<{children:ReactNode}> {
  state = {failed:false}
  static getDerivedStateFromError() {return {failed:true}}
  render() {
    if (!this.state.failed) return this.props.children
    return <section className="card p-5" role="alert">
      <p>This screen could not load. Check your connection or refresh after an update.</p>
      <button className="control mt-4" onClick={()=>location.reload()}>Reload screen</button>
    </section>
  }
}

type Destination = 'home' | 'product_list' | 'business_list' | 'add_price' | 'add_business' |
  'login' | 'profile' | 'my_prices' | 'notifications' | 'v3_shell' | 'v3_discover'
const { urls, signedIn, market, csrf, currency, preferred }: {
  csrf: string; currency: string; preferred: boolean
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

function Preference() {
  return <form method="post" action="preference/">
    <input type="hidden" name="csrfmiddlewaretoken" value={csrf}/>
    <button className="control w-full text-sm font-semibold text-brand" name="home" value={preferred?'classic':'v3'}>
      {preferred?'Restore classic homepage':'Make V3 my homepage'}
    </button>
  </form>
}

function Home() {
  return <>
    <section className="rounded-3xl bg-brand p-6 text-white sm:p-9">
      {market && <p className="mb-3 flex items-center gap-1 text-sm"><MapPin size={16} /> Market · {market}</p>}
      <h1 className="mb-6 text-4xl font-bold tracking-tight sm:text-5xl">Find better prices.</h1>
      <ProductSearch />
    </section>
    <Install />
    <h2 className="mt-3 text-xl font-bold">Quick links</h2>
    <Action href="#/explore?mode=businesses" label="Find a business" icon={Store} />
    <Action href="#/post" label="Share a price" icon={Tag} />
    <Action href="#/earn" label="Practise marketing" icon={GraduationCap} />
    <Action href="#/tools" label="More tools and country" icon={Grid2X2} />
    <Preference />
  </>
}

function Profile() {
  return <>
    <h1 className="text-3xl font-bold">Profile</h1>
    <Install />
    <Preference />
    <Action href="#/tools" label="More tools and country" icon={Grid2X2} />
    {signedIn ? <>
      <Action href={urls.profile} label="My account" icon={UserRound} />
      <Action href={urls.my_prices} label="My prices" icon={Tag} />
      <Action href="#/notifications" label="Notifications" icon={Bell} />
    </> : <Action href={urls.login + '?next=' + encodeURIComponent(urls.v3_shell + '#/profile')} label="Sign in" icon={UserRound} />}
  </>
}

function Shell() {
  if(offlineShell) return <main className="mx-auto grid max-w-xl grid-cols-1 gap-4 p-4">
    <p className="wordmark text-3xl font-bold">wikonomi</p>
    <PriceForm csrf="" currency={lastMarket.currency || 'confirm online'} classic="" business="" />
  </main>
  return <OnlineShell />
}

function OnlineShell() {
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
      <AlertBell />
      <a className="py-3 text-sm font-bold text-brand" href={urls.home + "?classic=1"}>Classic site</a>
    </header>
    <main ref={main} tabIndex={-1} className="outline-none">
      <div key={pathname} className="page-enter grid grid-cols-1 gap-4">
        <RouteBoundary>
        <Suspense fallback={<p role="status" className="card p-5 motion-safe:animate-pulse">Loading…</p>}>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/explore" element={<Discovery endpoint={urls.v3_discover} />} />
          <Route path="/store/:id" element={<Catalogue kind="store" />} />
          <Route path="/product/:id" element={<Catalogue kind="product" />} />
          <Route path="/post" element={<PriceForm csrf={csrf} currency={currency} classic={urls.add_price} business={urls.add_business} />} />
          <Route path="/earn" element={<Earn />} />
          <Route path="/notifications" element={<Inbox />} />
          <Route path="/tools" element={<ToolsPage csrf={csrf} market={market} />} />
          <Route path="/profile" element={<Profile />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        </Suspense>
        </RouteBoundary>
      </div>
    </main>
    <nav aria-label="Main" className="fixed z-10 inset-x-0 bottom-0 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)]">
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
