import assert from 'node:assert/strict'
import test from 'node:test'
import {
  calendarToday,
  isPlayableStatus,
  resolveCalendarMonth,
  shiftMonth,
} from '../src/entities/calendarEntry.ts'
import { BrowseChallengesInteractor } from '../src/home/useCases/browseChallenges/browseChallengesInteractor.ts'
import { BrowseChallengesPresenter } from '../src/home/useCases/browseChallenges/browseChallengesPresenter.ts'

const OCTOBER = { year: 2026, month: 10 }
const entry = (date, status = 'none') => ({
  date,
  status,
  stars: null,
  challenge: null,
})
const signal = () => new AbortController().signal
const recorder = () => {
  const outputs = []
  return { outputs, boundary: { present: (output) => outputs.push(output) } }
}
const gatewayReturning = (entries) => {
  const calls = []
  return {
    calls,
    async browseChallenges(month, requestSignal) {
      calls.push({ month, signal: requestSignal })
      return entries
    },
  }
}

// prettier-ignore
test('browseChallenges presents the entries for the requested month', async () => {
  const { outputs, boundary } = recorder()
  const entries = [entry('2026-10-01'), entry('2026-10-02', 'missed')]
  const gateway = gatewayReturning(entries)
  const controller = new AbortController()
  await new BrowseChallengesInteractor(gateway, boundary).execute({ month: OCTOBER, signal: controller.signal })
  assert.deepEqual(gateway.calls, [{ month: OCTOBER, signal: controller.signal }])
  assert.deepEqual(outputs, [{ status: 'ready', month: OCTOBER, entries }])
})

// prettier-ignore
test('browseChallenges rejects invalid months and reports gateway failures', async () => {
  const invalidGateway = gatewayReturning([])
  const cases = [[{ year: 2026, month: 13 }, invalidGateway, 'Month must be between 1 and 12.'], [OCTOBER, { async browseChallenges() { throw new Error('calendar unavailable') } }, 'calendar unavailable'], [OCTOBER, { async browseChallenges() { throw 'boom' } }, 'Could not load the calendar.']]
  for (const [month, gateway, message] of cases) {
    const { outputs, boundary } = recorder()
    await new BrowseChallengesInteractor(gateway, boundary).execute({ month, signal: signal() })
    assert.deepEqual(outputs, [{ status: 'error', month, message, entries: [] }])
  }
  assert.equal(invalidGateway.calls.length, 0)
})

// prettier-ignore
test('browseChallenges skips aborted requests and presents nothing when aborted mid-load', async () => {
  const pre = recorder()
  const preController = new AbortController(); preController.abort()
  const gateway = gatewayReturning([])
  await new BrowseChallengesInteractor(gateway, pre.boundary).execute({ month: OCTOBER, signal: preController.signal })
  assert.deepEqual([gateway.calls.length, pre.outputs.length], [0, 0])
  const mid = recorder()
  const midController = new AbortController()
  await new BrowseChallengesInteractor({ async browseChallenges() { midController.abort(); return [entry('2026-10-01')] } }, mid.boundary).execute({ month: OCTOBER, signal: midController.signal })
  assert.equal(mid.outputs.length, 0)
})

// prettier-ignore
test('browseChallenges presenter passes entries through and surfaces errors', () => {
  const results = []
  const presenter = new BrowseChallengesPresenter((result) => results.push(result))
  presenter.present({ status: 'ready', month: OCTOBER, entries: [entry('2026-10-01')] })
  presenter.present({ status: 'error', month: OCTOBER, message: 'nope', entries: [] })
  assert.deepEqual(results, [{ month: OCTOBER, entries: [entry('2026-10-01')], error: '' }, { month: OCTOBER, entries: [], error: 'nope' }])
})

// prettier-ignore
test('month navigation and reference dates follow the calendar', () => {
  assert.deepEqual([shiftMonth({ year: 2026, month: 12 }, 1), shiftMonth({ year: 2026, month: 1 }, -1), shiftMonth({ year: 2026, month: 5 }, 0)], [{ year: 2027, month: 1 }, { year: 2025, month: 12 }, { year: 2026, month: 5 }])
  assert.deepEqual(resolveCalendarMonth('2026-11-21', null), { year: 2026, month: 11 })
  assert.deepEqual(resolveCalendarMonth('2026-10-15', null), { year: 2026, month: 10 })
  assert.deepEqual(resolveCalendarMonth('2026-10-15', { year: 2026, month: 12 }), { year: 2026, month: 12 })
})

// prettier-ignore
test('calendarToday uses Toronto dates across DST, leap day, and year rollover', () => {
  const cases = [['2026-10-16T03:30:00Z', '2026-10-15'], ['2026-03-08T06:59:00Z', '2026-03-08'], ['2026-03-08T07:00:00Z', '2026-03-08'], ['2026-11-01T05:59:00Z', '2026-11-01'], ['2026-11-01T06:00:00Z', '2026-11-01'], ['2027-01-01T04:59:00Z', '2026-12-31'], ['2028-02-29T12:00:00Z', '2028-02-29']]
  for (const [iso, expected] of cases) assert.equal(calendarToday(new Date(iso)), expected, iso)
})

// prettier-ignore
test('only today, missed, and completed statuses are playable', () => {
  for (const status of ['available', 'missed', 'completed']) assert.equal(isPlayableStatus(status), true, status)
  for (const status of ['upcoming', 'none']) assert.equal(isPlayableStatus(status), false, status)
})
