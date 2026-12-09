import assert from 'node:assert/strict'
import test from 'node:test'
import { LoadStreakInteractor } from '../src/home/useCases/loadStreak/loadStreakInteractor.ts'
import { LoadStreakPresenter } from '../src/home/useCases/loadStreak/loadStreakPresenter.ts'

const days = ['2026-11-16', '2026-11-17', '2026-11-18']

async function run(gateway, input) {
  const outputs = []
  const interactor = new LoadStreakInteractor(gateway, {
    present: (output) => outputs.push(output),
  })
  await interactor.execute(input)
  return outputs
}

function gatewayWith(challengeDays) {
  return {
    calls: [],
    async loadProgress(username, signal) {
      this.calls.push({ username, signal })
      return { scores: {}, challengeDays, challengeDayCounts: {} }
    },
  }
}

test('loadStreak counts consecutive challenge days through today', async () => {
  const gateway = gatewayWith(days)
  const signal = new AbortController().signal
  const outputs = await run(gateway, {
    username: 'kenny',
    today: '2026-11-18',
    signal,
  })
  assert.deepEqual(gateway.calls, [{ username: 'kenny', signal }])
  assert.deepEqual(outputs, [
    {
      status: 'ready',
      username: 'kenny',
      streak: 3,
      challengeDayCounts: {},
    },
  ])
})

test('loadStreak keeps a streak that ended yesterday and resets after a gap', async () => {
  const signal = new AbortController().signal
  const yesterday = await run(gatewayWith(days), {
    username: 'kenny',
    today: '2026-11-19',
    signal,
  })
  assert.equal(yesterday[0].streak, 3)
  const gap = await run(gatewayWith(days), {
    username: 'kenny',
    today: '2026-11-21',
    signal,
  })
  assert.equal(gap[0].streak, 0)
})

test('loadStreak reports gateway failures', async () => {
  const outputs = await run(
    {
      async loadProgress() {
        throw new Error('Backend down.')
      },
    },
    {
      username: 'kenny',
      today: '2026-11-18',
      signal: new AbortController().signal,
    },
  )
  assert.deepEqual(outputs, [
    { status: 'error', username: 'kenny', message: 'Backend down.' },
  ])
})

test('loadStreak ignores aborted requests', async () => {
  const before = new AbortController()
  before.abort()
  const gateway = gatewayWith(days)
  assert.deepEqual(
    await run(gateway, {
      username: 'kenny',
      today: '2026-11-18',
      signal: before.signal,
    }),
    [],
  )
  assert.equal(gateway.calls.length, 0)

  const during = new AbortController()
  const outputs = await run(
    {
      async loadProgress() {
        during.abort()
        return { scores: {}, challengeDays: days, challengeDayCounts: {} }
      },
    },
    { username: 'kenny', today: '2026-11-18', signal: during.signal },
  )
  assert.deepEqual(outputs, [])
})

test('loadStreak presenter maps errors to a zero streak for that user', () => {
  const viewModels = []
  const presenter = new LoadStreakPresenter((viewModel) =>
    viewModels.push(viewModel),
  )
  presenter.present({
    status: 'ready',
    username: 'kenny',
    streak: 4,
    challengeDayCounts: { '2026-11-18': 2 },
  })
  presenter.present({ status: 'error', username: 'kenny', message: 'Nope.' })
  assert.deepEqual(viewModels, [
    {
      username: 'kenny',
      value: 4,
      challengeDayCounts: { '2026-11-18': 2 },
    },
    { username: 'kenny', value: 0, challengeDayCounts: null },
  ])
})
