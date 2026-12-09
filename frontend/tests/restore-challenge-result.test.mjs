import assert from 'node:assert/strict'
import test from 'node:test'
import { RestoreChallengeResultInteractor } from '../src/results/useCases/restoreChallengeResult/restoreChallengeResultInteractor.ts'
import { result } from './support/fixtures.mjs'
import { recordingOutput } from './support/fakes.mjs'
import { memoryResultStorage } from './support/storage.mjs'

function make(storage) {
  const output = recordingOutput()
  return {
    output,
    interactor: new RestoreChallengeResultInteractor(storage, output),
  }
}

test('a fresh completion seed is validated, persisted, and presented', () => {
  const storage = memoryResultStorage()
  const { output, interactor } = make(storage)
  interactor.execute({ slug: 'forgot-password-x3', seed: result() })
  assert.deepEqual(output.outputs[0].result, result())
  assert.deepEqual(storage.saves, [result()])
})

test('a reload restores the retained result from storage', () => {
  const { output, interactor } = make(memoryResultStorage(result()))
  interactor.execute({ slug: 'forgot-password-x3', seed: null })
  assert.equal(output.outputs[0].status, 'ready')
  assert.deepEqual(output.outputs[0].result, result())
})

test('a result for another challenge route is unavailable without clearing it', () => {
  const storage = memoryResultStorage(result())
  const { output, interactor } = make(storage)
  interactor.execute({ slug: 'charged-twice', seed: null })
  assert.equal(output.outputs[0].status, 'unavailable')
  assert.equal(storage.clears, 0)
  assert.deepEqual(storage.load(), result())
})

test('a null slug restores any retained result for background claiming', () => {
  const { output, interactor } = make(memoryResultStorage(result()))
  interactor.execute({ slug: null, seed: null })
  assert.equal(output.outputs[0].status, 'ready')
})

const unavailable = [
  ['malformed stored results are cleared', { attemptId: 'broken' }],
  ['missing stored results are unavailable', null],
]

for (const [name, initial] of unavailable) {
  test(name, () => {
    const storage = memoryResultStorage(initial)
    const { output, interactor } = make(storage)
    interactor.execute({ slug: 'forgot-password-x3', seed: null })
    assert.equal(output.outputs[0].status, 'unavailable')
    assert.match(output.outputs[0].message, /no longer available/)
  })
}
