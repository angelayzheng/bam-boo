import assert from 'node:assert/strict'
import test from 'node:test'
import { StartChallengeInteractor } from '../src/challenge/useCases/startChallenge/startChallengeInteractor.ts'
import { createSessionStore } from '../src/challenge/useCases/sessionStore.ts'
import { opening, snapshot } from './support/fixtures.mjs'
import { recordingOutput } from './support/fakes.mjs'
import { memoryAttemptStorage } from './support/storage.mjs'

function make({ gateway, storage = memoryAttemptStorage() }) {
  const output = recordingOutput()
  const interactor = new StartChallengeInteractor(
    gateway,
    storage,
    output,
    createSessionStore(),
  )
  return { output, storage, interactor }
}

const input = (signal = new AbortController().signal) => ({
  slug: 'forgot-password-x3',
  signal,
})

test('starting a new challenge stores the attempt and presents the opening', async () => {
  const { output, storage, interactor } = make({
    gateway: {
      start: async (slug, signal) => {
        assert.equal(slug, 'forgot-password-x3')
        assert.ok(signal instanceof AbortSignal)
        return snapshot()
      },
      load: async () => {
        throw new Error('should not resume without a stored attempt')
      },
    },
  })
  await interactor.execute(input())
  assert.deepEqual(
    output.outputs.map(({ status }) => status),
    ['loading', 'ready'],
  )
  assert.equal(output.outputs.at(-1).session.stage, 'tone')
  assert.equal(storage.load('forgot-password-x3'), 'attempt-1')
})

test('stored attempts resume, restart after completion, or restart when stale', async () => {
  let starts = 0
  const resumed = make({
    storage: memoryAttemptStorage({ 'forgot-password-x3': 'stored-attempt' }),
    gateway: {
      load: async (attemptId) => {
        assert.equal(attemptId, 'stored-attempt')
        return snapshot({
          attemptId: 'stored-attempt',
          stage: 'conversation',
          conversation: [opening],
        })
      },
      start: async () => {
        starts += 1
        return snapshot()
      },
    },
  })
  await resumed.interactor.execute(input())
  assert.equal(starts, 0)
  assert.equal(resumed.output.outputs.at(-1).session.stage, 'conversation')
  assert.equal(resumed.storage.load('forgot-password-x3'), 'stored-attempt')

  const completed = make({
    storage: memoryAttemptStorage({
      'forgot-password-x3': 'completed-attempt',
    }),
    gateway: {
      load: async () =>
        snapshot({ attemptId: 'completed-attempt', stage: 'completed' }),
      start: async () => snapshot({ attemptId: 'new-attempt' }),
    },
  })
  await completed.interactor.execute(input())
  assert.deepEqual(completed.storage.cleared, ['forgot-password-x3'])
  assert.equal(completed.output.outputs.at(-1).session.attemptId, 'new-attempt')

  const stale = make({
    storage: memoryAttemptStorage({ 'forgot-password-x3': 'stale-attempt' }),
    gateway: {
      load: async () => null,
      start: async () => snapshot({ attemptId: 'new-attempt' }),
    },
  })
  await stale.interactor.execute(input())
  assert.equal(stale.output.outputs.at(-1).session.attemptId, 'new-attempt')
})
