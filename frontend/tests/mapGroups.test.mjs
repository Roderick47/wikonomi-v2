import {test} from 'node:test'
import assert from 'node:assert/strict'
import {mapGroups,nextSplit,coverage} from '../src/mapGroups.ts'

test('153 results drill down through districts and branches before fanning out',()=>{
  const pins=Array.from({length:153},(_,i)=>({x:i<100?0:9,y:i<50?0:1}))
  const at=z=>mapGroups(pins,p=>({x:p.x*2**(z-6),y:p.y*2**(z-6)}))
  const [country]=at(6)
  assert.equal(country.rows.length,153)
  assert.equal(nextSplit(country.radius,6,19),8)
  const districts=at(8)
  assert.deepEqual(districts.map(g=>g.rows.length),[100,53])
  assert.equal(nextSplit(districts[0].radius,8,19),11)
  const streets=at(11)
  assert.deepEqual(streets.map(g=>g.rows.length),[50,50,53])
  assert.ok(streets.every(g=>nextSplit(g.radius,11,19)===null))
})

test('only groups inseparable at maximum zoom may spread',()=>{
  assert.equal(nextSplit(14,18,19),19)
  assert.equal(nextSplit(13.9,18,19),null)
  assert.equal(nextSplit(0,5,19),null)
  assert.equal(nextSplit(25,19,19),null)
  assert.equal(nextSplit(1,14,19),19)
})

test('branch colour reflects priced products and caps at ten',()=>{
  for(const [priceCount,percent] of [[0,0],[1,10],[5,50],[9,90],[10,100],[18,100]]){
    assert.deepEqual(coverage([{priceCount}]),{count:priceCount,percent})
  }
})

test('empty, mixed and fully coloured groups use the same scale',()=>{
  const group=(...counts)=>coverage(counts.map(priceCount=>({priceCount})))
  assert.equal(group(...Array(153).fill(0)).percent,0)
  assert.deepEqual(group(0,2,4),{count:6,percent:60})
  assert.deepEqual(group(0,6,7),{count:13,percent:100})
  assert.equal(coverage([{},{}]).percent,20)
})
