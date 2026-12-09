import assert from 'node:assert/strict'
import test from 'node:test'
import { resultStorage } from '../src/results/dataAccessInterface/resultStorageService.ts'
import { result } from './support/fixtures.mjs'
import { mockSessionStorage } from './support/storage.mjs'

test('stores and clears the retained result', (t) => {
  mockSessionStorage(t)
  const retained = result()
  assert.equal(resultStorage.load(), null)
  resultStorage.save(retained)
  assert.deepEqual(resultStorage.load(), retained)
  resultStorage.clear()
  assert.equal(resultStorage.load(), null)
})

test('malformed retained results are removed', (t) => {
  const values = mockSessionStorage(t)
  values.set('bam-boo:last-challenge-result', '{not json')
  assert.equal(resultStorage.load(), null)
  assert.equal(values.size, 0)
})

test('unavailable session storage degrades safely', (t) => {
  mockSessionStorage(t, { fail: true })

  assert.equal(resultStorage.load(), null)
  assert.doesNotThrow(() => resultStorage.save(result()))
  assert.doesNotThrow(() => resultStorage.clear())
})
