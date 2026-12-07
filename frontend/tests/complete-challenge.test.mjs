import assert from 'node:assert/strict'
import test from 'node:test'
import { CompleteChallengeInteractor } from '../src/challenge/useCases/completeChallenge/completeChallengeInteractor.ts'
import {
  actionSnapshot as snapshot,
  completedSnapshot,
} from './support/fixtures.mjs'
import { recordingOutput, sessionStoreFor } from './support/fakes.mjs'
import { memoryAttemptStorage } from './support/storage.mjs'

function make(gateway, initial = snapshot()) {
  const output = recordingOutput()
  const storage = memoryAttemptStorage()
  const interactor = new CompleteChallengeInteractor(
    sessionStoreFor(initial),
    gateway,
    output,
    storage,
  )
  return { output, storage, interactor }
}

const run = (interactor) =>
  interactor.execute({ signal: new AbortController().signal })
const errorMessage = 'Could not submit your action. Please try again.'

test('completion uses the server snapshot and clears the attempt', async () => {
  const { output, storage, interactor } = make({
    submitAction: async (attemptId, answer, signal) => {
      assert.equal(attemptId, 'attempt-1')
      assert.equal(answer, 'Reset the password.')
      assert.ok(signal instanceof AbortSignal)
      return completedSnapshot()
    },
  })
  interactor.setAction({ action: 'Reset the password.' })
  await run(interactor)
  const completed = output.outputs.at(-1)
  assert.equal(completed.status, 'complete')
  assert.equal(completed.result.score, 3)
  assert.equal(completed.result.userId, null)
  assert.equal(completed.result.saved, false)
  assert.deepEqual(storage.cleared, ['forgot-password-x3'])
})

test('a lost action response recovers the completed run from the server', async () => {
  const { output, storage, interactor } = make({
    submitAction: async () => {
      throw new Error('Network request failed.')
    },
    load: async () => completedSnapshot(),
  })
  interactor.setAction({ action: 'Reset the password.' })
  await run(interactor)
  const completed = output.outputs.at(-1)
  assert.equal(completed.status, 'complete')
  assert.equal(completed.result.score, 3)
  assert.deepEqual(storage.cleared, ['forgot-password-x3'])
})

test('a failed recovery keeps the action retryable', async () => {
  const { output, interactor } = make({
    submitAction: async () => {
      throw new Error(errorMessage)
    },
    load: async () => {
      throw new Error('Reload failed.')
    },
  })
  interactor.setAction({ action: 'Reset the password.' })
  await run(interactor)
  const state = output.outputs.at(-1).session
  assert.equal(output.outputs.at(-1).status, 'ready')
  assert.equal(state.stage, 'action')
  assert.equal(state.actionPending, false)
  assert.equal(state.actionError, errorMessage)
})

test('empty actions and non-action stages cannot complete', async () => {
  const guards = [
    [snapshot(), '   '],
    [snapshot({ stage: 'conversation' }), 'Reset the password.'],
  ]
  for (const [initial, action] of guards) {
    let calls = 0
    const { output, interactor } = make(
      {
        submitAction: async () => {
          calls += 1
          return completedSnapshot()
        },
      },
      initial,
    )
    interactor.setAction({ action })
    await run(interactor)
    assert.equal(calls, 0)
    assert.equal(output.outputs.length, 1)
    assert.equal(output.outputs.at(-1).session.actionPending, false)
  }
})

test('an aborted request presents only the pending state', async () => {
  const controller = new AbortController()
  const { output, interactor } = make({
    submitAction: async () => {
      controller.abort()
      throw new Error('aborted')
    },
  })
  interactor.setAction({ action: 'Reset the password.' })
  await interactor.execute({ signal: controller.signal })
  assert.equal(output.outputs.length, 2)
  assert.equal(output.outputs.at(-1).session.actionPending, true)
  assert.equal(output.outputs.at(-1).session.actionError, '')
})
