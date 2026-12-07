import assert from 'node:assert/strict'
import test from 'node:test'
import { ClaimChallengeResultInteractor } from '../src/results/useCases/claimChallengeResult/claimChallengeResultInteractor.ts'
import { ResultClaimError } from '../src/results/boundaries/dataAccessInterfaces.ts'
import { claimableResult as result, user } from './support/fixtures.mjs'
import { recordingOutput } from './support/fakes.mjs'
import { memoryResultStorage } from './support/storage.mjs'

function make(gateway) {
  const output = recordingOutput()
  const storage = memoryResultStorage()
  return {
    output,
    storage,
    interactor: new ClaimChallengeResultInteractor(gateway, storage, output),
  }
}

const input = ({
  result: value = result(),
  currentUser = user,
  signal,
} = {}) => ({
  result: value,
  user: currentUser,
  sessionLoading: false,
  signal: signal ?? new AbortController().signal,
})

test('a claimable result is claimed, persisted, and marked saved', async () => {
  const { output, storage, interactor } = make({
    claimAttempt: async (attemptId, slug, signal) => {
      assert.equal(attemptId, 'attempt-1')
      assert.equal(slug, 'forgot-password-x3')
      assert.ok(signal instanceof AbortSignal)
      return { total_score: 3 }
    },
  })
  await interactor.execute(input())
  assert.deepEqual(
    output.outputs.map(({ status }) => status),
    ['saving', 'saved'],
  )
  assert.deepEqual(output.outputs.at(-1), {
    status: 'saved',
    result: result({ userId: 7, saved: true }),
    claimed: true,
  })
  assert.deepEqual(storage.saves, [result({ userId: 7, saved: true })])
})

test('an expired session presents unauthorized instead of a generic error', async () => {
  const { output, interactor } = make({
    claimAttempt: async () => {
      throw new ResultClaimError('Authentication required.', 'unauthorized')
    },
  })
  await interactor.execute(input())
  assert.deepEqual(
    output.outputs.map(({ status }) => status),
    ['saving', 'unauthorized'],
  )
})

test('a persistence failure after a successful claim is retryable', async () => {
  const { output, storage, interactor } = make({
    claimAttempt: async () => ({ total_score: 3 }),
  })
  storage.save = () => {
    throw new Error('Session storage is unavailable.')
  }
  await interactor.execute(input())
  assert.deepEqual(
    output.outputs.map(({ status }) => status),
    ['saving', 'error'],
  )
  assert.equal(output.outputs.at(-1).message, 'Session storage is unavailable.')
})

const abortedClaims = [
  [
    'aborting after the claim response presents only saving',
    (controller) => async () => {
      controller.abort()
      return { total_score: 3 }
    },
  ],
  [
    'a cancelled claim presents nothing beyond saving',
    (controller) => async () => {
      controller.abort()
      throw new Error('aborted')
    },
  ],
]

for (const [name, makeClaim] of abortedClaims) {
  test(name, async () => {
    const controller = new AbortController()
    const { output, interactor } = make({
      claimAttempt: makeClaim(controller),
    })
    await interactor.execute(input({ signal: controller.signal }))
    assert.deepEqual(
      output.outputs.map(({ status }) => status),
      ['saving'],
    )
  })
}
