import assert from 'node:assert/strict'
import test from 'node:test'
import { ClaimChallengeResultInteractor } from '../src/results/useCases/claimChallengeResult/claimChallengeResultInteractor.ts'
import { ClaimChallengeResultPresenter } from '../src/results/useCases/claimChallengeResult/claimChallengeResultPresenter.ts'
import { ResultClaimError } from '../src/results/boundaries/dataAccessInterfaces.ts'
import { claimableResult as result, user } from './support/fixtures.mjs'
import { recordingOutput } from './support/fakes.mjs'

function memoryStorage() {
  const saves = []
  return {
    saves,
    load: () => null,
    save: (next) => saves.push(next),
    clear: () => {},
  }
}

function make(gateway) {
  const output = recordingOutput()
  const storage = memoryStorage()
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
  sessionLoading = false,
} = {}) => ({
  result: value,
  user: currentUser,
  sessionLoading,
  signal: signal ?? new AbortController().signal,
})

test('session loading is checked before any claim decision', async () => {
  let calls = 0
  const { output, interactor } = make({
    claimAttempt: async () => {
      calls += 1
    },
  })
  await interactor.execute(input({ sessionLoading: true }))
  assert.equal(calls, 0)
  assert.equal(output.outputs[0].status, 'checking')
})

test('guests are not claimed', async () => {
  let calls = 0
  const { output, interactor } = make({
    claimAttempt: async () => {
      calls += 1
    },
  })
  await interactor.execute(input({ currentUser: null }))
  assert.equal(calls, 0)
  assert.equal(output.outputs[0].status, 'guest')
})

test('already saved results are presented without another claim', async () => {
  let calls = 0
  const { output, interactor } = make({
    claimAttempt: async () => {
      calls += 1
    },
  })
  await interactor.execute(
    input({ result: result({ userId: 7, saved: true }) }),
  )
  assert.equal(calls, 0)
  assert.deepEqual(output.outputs[0], {
    status: 'saved',
    result: result({ userId: 7, saved: true }),
    claimed: false,
  })
})

test('results owned by another account are not claimed', async () => {
  let calls = 0
  const { output, interactor } = make({
    claimAttempt: async () => {
      calls += 1
    },
  })
  await interactor.execute(input({ result: result({ userId: 9 }) }))
  assert.equal(calls, 0)
  assert.equal(output.outputs[0].status, 'other-account')
})

test('invalid results are rejected before any claim', async () => {
  let calls = 0
  const { output, interactor } = make({
    claimAttempt: async () => {
      calls += 1
    },
  })
  await interactor.execute(input({ result: result({ score: 9 }) }))
  assert.equal(calls, 0)
  assert.equal(output.outputs[0].status, 'invalid')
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

test('a failed claim presents a retryable error', async () => {
  const { output, interactor } = make({
    claimAttempt: async () => {
      throw new ResultClaimError(
        'Could not save your score. Please try again.',
        'failed',
      )
    },
  })
  await interactor.execute(input())
  assert.equal(output.outputs.at(-1).status, 'error')
  assert.equal(
    output.outputs.at(-1).message,
    'Could not save your score. Please try again.',
  )
})

test('the presenter reports claimed results and unauthorized sessions', async () => {
  const views = []
  const claimed = []
  let unauthorized = 0
  const output = new ClaimChallengeResultPresenter(
    (view) => views.push(view),
    (value) => claimed.push(value),
    () => {
      unauthorized += 1
    },
  )
  const storage = memoryStorage()

  await new ClaimChallengeResultInteractor(
    { claimAttempt: async () => ({ total_score: 3 }) },
    storage,
    output,
  ).execute(input())
  assert.equal(views.at(-1).status, 'saved')
  assert.equal(claimed.length, 1)

  await new ClaimChallengeResultInteractor(
    {
      claimAttempt: async () => {
        throw new ResultClaimError('Authentication required.', 'unauthorized')
      },
    },
    storage,
    output,
  ).execute(input())
  assert.equal(unauthorized, 1)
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

test('aborting after the claim response presents only saving', async () => {
  const controller = new AbortController()
  const { output, interactor } = make({
    claimAttempt: async () => {
      controller.abort()
      return { total_score: 3 }
    },
  })

  await interactor.execute(input({ signal: controller.signal }))

  assert.deepEqual(
    output.outputs.map(({ status }) => status),
    ['saving'],
  )
})

test('a cancelled claim presents nothing beyond saving', async () => {
  const controller = new AbortController()
  const { output, interactor } = make({
    claimAttempt: async () => {
      controller.abort()
      throw new Error('aborted')
    },
  })
  await interactor.execute(input({ signal: controller.signal }))
  assert.deepEqual(
    output.outputs.map(({ status }) => status),
    ['saving'],
  )
})
