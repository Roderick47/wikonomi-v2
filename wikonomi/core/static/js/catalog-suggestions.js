// Delegation also covers fields mounted by the React router and guide formsets.
(() => {
  const fields = {
    product_name: 'product', business_name: 'business', organization_name: 'business',
    business_location: 'branch'
  }
  let serial = 0
  const pending = new WeakMap()
  function suggest(event) {
    const field = event.target
    if (!(field instanceof HTMLInputElement) || !field.form) return
    const kind = field.dataset.suggest || fields[field.name] ||
      (field.name === 'name' && field.form.dataset.formKind === 'business' ? 'business' : null)
    if (!kind) return
    const store = field.form.elements.namedItem('business_name')?.value || ''
    if (kind === 'business' && event.type === 'input') {
      const branch = field.form.elements.namedItem('business_location')
      if (branch) {
        branch.value = ''
        branch.list?.replaceChildren()
      }
    }
    if (!field.list) {
      const list = document.createElement('datalist')
      list.id = 'wk-suggestions-' + (++serial)
      field.after(list)
      field.setAttribute('list', list.id)
    }
    const previous = pending.get(field)
    previous?.abort()
    const controller = new AbortController()
    pending.set(field, controller)
    const timer = setTimeout(async () => {
      const params = new URLSearchParams({kind, q:field.value.trim()})
      if (kind === 'branch') params.set('store', store)
      try {
        const response = await fetch('/v3/api/suggest/?' + params, {signal:controller.signal})
        if (!response.ok) return
        const {names} = await response.json()
        if (!controller.signal.aborted && field.isConnected)
          field.list.replaceChildren(...names.map(name => new Option(name, name)))
      } catch { /* Free text and existing options still work offline. */ }
    }, 180)
    controller.signal.addEventListener('abort', () => clearTimeout(timer))
  }
  document.addEventListener('focusin', suggest)
  document.addEventListener('input', suggest)
})()
