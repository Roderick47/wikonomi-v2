import { test } from 'node:test'
import assert from 'node:assert/strict'
import { compare, kina } from '../src/prices.ts'

const offers = [
  {store:'A', suburb:'Gordons', toea:1250, observed:'2026-10-12'},
  {store:'B', suburb:'Boroko', toea:995, observed:'2026-10-01'},
]
test('sort by numeric price or ISO date without mutating the input', () => {
  assert.equal(compare(offers, '', false)[0].store, 'B')
  assert.equal(compare(offers, '', true)[0].store, 'A')
  assert.equal(offers[0].store, 'A')
})
test('match a suburb, handle missing prices and preserve toea', () => {
  assert.deepEqual(compare(offers, '  BORO ', false), [offers[1]])
  assert.deepEqual(compare(offers, 'missing', true), [])
  assert.equal(kina(1205), 'K12.05')
})
