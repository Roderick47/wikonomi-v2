export type Offer = { store: string; suburb: string; toea: number; observed: string }

export function kina(toea: number) {
  return 'K' + (toea / 100).toFixed(2)
}

export function compare(offers: readonly Offer[], query: string, recent: boolean) {
  const term = query.trim().toLowerCase()
  return offers
    .filter(({ store, suburb }) => (store + ' ' + suburb).toLowerCase().includes(term))
    .sort((a, b) => (recent && b.observed.localeCompare(a.observed)) || a.toea - b.toea)
}
