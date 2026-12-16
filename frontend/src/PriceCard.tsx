import { kina, type Offer } from './prices'

const date = new Intl.DateTimeFormat('en-GB', {
  day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC'
})

export function PriceCard({ offer, lowest }: { offer: Offer; lowest: boolean }) {
  return <li className="card flex flex-wrap items-center justify-between gap-3 p-5">
    <div>
      <h3 className="font-bold">{offer.store}</h3>
      <p className="text-sm text-muted">{offer.suburb}</p>
      <p className="mt-2 text-xs text-muted">
        Reported <time dateTime={offer.observed}>{date.format(new Date(offer.observed))}</time>
      </p>
    </div>
    <div className="text-right">
      <p className="text-2xl font-bold tabular-nums">{kina(offer.toea)}</p>
      {lowest && <span className="inline-block rounded-full bg-mint px-2 py-1 text-xs font-bold text-positive">Lowest shown</span>}
    </div>
  </li>
}
