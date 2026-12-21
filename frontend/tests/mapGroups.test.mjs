import {test} from 'node:test'
import assert from 'node:assert/strict'
import {mapGroups,nextSplit} from '../src/mapGroups.ts'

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
