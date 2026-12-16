// WhiteNoise transparently negotiates these sidecars after collectstatic.
import { readFileSync, writeFileSync, readdirSync, statSync } from 'node:fs'
import { brotliCompressSync, gzipSync } from 'node:zlib'
import { fileURLToPath } from 'node:url'

const root = fileURLToPath(new URL('../wikonomi/core/static/v3/', import.meta.url))
const manifest = JSON.parse(readFileSync(root+'manifest.json', 'utf8'))
const visited = new Set()
const initial = new Set()
function visit(key) {
  if (visited.has(key)) return
  visited.add(key)
  const entry = manifest[key]
  for (const path of [entry.file, ...entry.css || [], ...entry.assets || []]) initial.add(path)
  for (const dep of entry.imports || []) visit(dep)
}
visit('src/shell.tsx')
let total = 0
for (const file of readdirSync(root+'assets')) {
  if (!/\.(css|js)$/.test(file)) continue
  const path = root+'assets/'+file
  const bytes = readFileSync(path)
  writeFileSync(path+'.gz', gzipSync(bytes,{level:9}))
  writeFileSync(path+'.br', brotliCompressSync(bytes))
}
for (const file of initial) {
  if (/LocationMap|Commerce|Earn|Discovery/.test(file)) throw Error('Unexpected eager route: '+file)
  total += statSync(root+file+(/\.(css|js)$/.test(file) ? '.gz' : '')).size
}
console.log('Initial assets, gzip plus fonts:',total,'bytes')
if (total > 130000) throw Error('V3 initial asset budget exceeded (130000 bytes)')
