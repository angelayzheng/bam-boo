import assert from 'node:assert/strict'
import test from 'node:test'
import {
  dayClickHandler,
  homeReferenceDate,
  initialCalendarViewModel,
  toWeekdayStreakViewModel,
  toCalendarViewModelFromEntries,
  toHomeChallengeViewModel,
} from '../src/home/viewModels/homeViewModel.ts'
import { formatChallengeDate } from '../src/viewModels/challengeDatePresenter.ts'

const OCTOBER = { year: 2026, month: 10 }
test('weekday streak view model maps current week counts and caps at five', () => {
  assert.deepEqual(
    toWeekdayStreakViewModel(
      {
        '2026-10-12': 0,
        '2026-10-13': 1,
        '2026-10-14': 7,
      },
      '2026-10-14',
    ),
    [
      { day: 'Mon', date: '2026-10-12', count: 0 },
      { day: 'Tue', date: '2026-10-13', count: 1 },
      { day: 'Wed', date: '2026-10-14', count: 5 },
      { day: 'Thu', date: '2026-10-15', count: null },
      { day: 'Fri', date: '2026-10-16', count: null },
    ],
  )
})

test('an empty progress record marks elapsed weekdays as missed', () => {
  assert.deepEqual(
    toWeekdayStreakViewModel({}, '2026-10-15').map(({ count }) => count),
    [0, 0, 0, 0, null],
  )
})

const summary = {
  name: 'Forgot Password x3',
  slug: 'forgot-password-x3',
  challenge_date: '2026-10-15',
  difficulty: 1,
  category: 'account',
}
const challengeFor = (slug, name, date) => ({
  ...summary,
  slug,
  name,
  challenge_date: date,
})
const entry = (date, status, stars, challenge) => ({
  date,
  status,
  stars,
  challenge,
})
const dayOf = (viewModel, day) =>
  viewModel.days.find((cell) => cell.day === day)
const freezeToday = (t) => {
  t.mock.timers.enable({
    apis: ['Date'],
    now: new Date('2026-10-14T15:00:00Z'),
  })
  t.after(() => t.mock.timers.reset())
}

// prettier-ignore
test('calendar pads a Sunday-first grid and maps server status, scores, and missed days', () => {
  const entries = [entry('2026-10-14', 'missed', null, challengeFor('forgot-password-x3', 'Forgot Password x3', '2026-10-14')), entry('2026-10-15', 'completed', 2, summary)]
  const viewModel = toCalendarViewModelFromEntries(OCTOBER, entries, 3)
  assert.equal(viewModel.monthLabel, 'October 2026')
  assert.equal(viewModel.streak, 3)
  assert.equal(viewModel.days.length, 35)
  assert.ok(viewModel.days.slice(0, 4).every((day) => day.day === null && !day.inMonth))
  assert.equal(viewModel.days[4].day, 1)
  assert.deepEqual([viewModel.days[17].missed, viewModel.days[17].score], [true, null])
  assert.deepEqual([viewModel.days[18].day, viewModel.days[18].score, viewModel.days[18].hasChallenge, viewModel.days[18].missed], [15, 2, true, false])
})

// prettier-ignore
test('initial and short entry lists still render every day of the month', () => {
  const initial = initialCalendarViewModel('2026-10-15')
  assert.equal(initial.status, 'ready')
  assert.equal(initial.streak, 0)
  assert.ok(initial.days.filter((day) => day.inMonth).every((day) => !day.hasChallenge && day.score === null))
  assert.equal(toCalendarViewModelFromEntries(OCTOBER, [], 0).days.filter((day) => day.inMonth).length, 31)
})

// prettier-ignore
test('entries are placed by date even when unsorted and today is marked', () => {
  const viewModel = toCalendarViewModelFromEntries(OCTOBER, [entry('2026-10-15', 'completed', 3, summary), entry('2026-10-02', 'missed', null, challengeFor('old', 'Old One', '2026-10-02'))], 0, 'ready', '', '2026-10-15')
  assert.deepEqual([dayOf(viewModel, 15).score, dayOf(viewModel, 15).isToday, dayOf(viewModel, 2).missed, dayOf(viewModel, 3).hasChallenge], [3, true, true, false])
})

// prettier-ignore
test('playable days carry slugs and labels while upcoming and empty days are inert', () => {
  const entries = [entry('2026-10-10', 'missed', null, challengeFor('old', 'Old One', '2026-10-10')), entry('2026-10-11', 'completed', 2, challengeFor('done', 'Done One', '2026-10-11')), entry('2026-10-15', 'available', null, summary), entry('2026-10-16', 'upcoming', null, challengeFor('soon', 'Soon One', '2026-10-16'))]
  const viewModel = toCalendarViewModelFromEntries(OCTOBER, entries, 0, 'ready', '', '2026-10-15')
  assert.deepEqual([dayOf(viewModel, 10).clickable, dayOf(viewModel, 10).slug, dayOf(viewModel, 10).label], [true, 'old', 'Play Old One, missed on October 10'])
  assert.deepEqual([dayOf(viewModel, 11).clickable, dayOf(viewModel, 11).label], [true, 'Replay Done One, 2 of 3 stars, October 11'])
  assert.deepEqual([dayOf(viewModel, 15).clickable, dayOf(viewModel, 15).slug, dayOf(viewModel, 15).label], [true, 'forgot-password-x3', 'Start Forgot Password x3, October 15'])
  assert.deepEqual([dayOf(viewModel, 16).clickable, dayOf(viewModel, 16).slug], [false, 'soon'])
  assert.deepEqual([dayOf(viewModel, 12).clickable, dayOf(viewModel, 12).label], [false, 'October 12'])
})

// prettier-ignore
test('blank cells and playable statuses without a challenge are not clickable', () => {
  const empty = toCalendarViewModelFromEntries(OCTOBER, [], 0)
  assert.ok(empty.days.every((day) => day.clickable === false))
  assert.ok(empty.days.slice(0, 4).every((day) => day.label === undefined))
  assert.equal(dayOf(toCalendarViewModelFromEntries(OCTOBER, [entry('2026-10-15', 'available', null, null)], 0), 15).clickable, false)
})

// prettier-ignore
test("the home challenge card and reference date use today's date, not the challenge date", (t) => {
  freezeToday(t)
  const viewModel = toHomeChallengeViewModel(summary)
  assert.deepEqual([viewModel.dateLabel, viewModel.name, viewModel.available], ['Wednesday, October 14, 2026', 'Forgot Password x3', true])
  assert.notEqual(viewModel.dateLabel, formatChallengeDate(summary.challenge_date))
  assert.deepEqual([toHomeChallengeViewModel(null).dateLabel, toHomeChallengeViewModel(null).name, toHomeChallengeViewModel(null).available], ['Wednesday, October 14, 2026', null, false])
  assert.equal(homeReferenceDate(summary), '2026-10-14')
  assert.equal(homeReferenceDate({ ...summary, challenge_date: '2026-01-01' }), '2026-10-14')
  assert.equal(homeReferenceDate(null), '2026-10-14')
})

// prettier-ignore
test('dayClickHandler selects playable slugs and ignores upcoming or empty days', () => {
  const viewModel = toCalendarViewModelFromEntries(OCTOBER, [entry('2026-10-15', 'available', null, summary), entry('2026-10-16', 'upcoming', null, challengeFor('soon', 'Soon One', '2026-10-16'))], 0)
  const calls = []
  dayClickHandler(dayOf(viewModel, 15), (slug) => calls.push(slug))()
  assert.deepEqual(calls, ['forgot-password-x3'])
  assert.equal(dayClickHandler(dayOf(viewModel, 16), (slug) => calls.push(slug)), undefined)
  assert.equal(dayClickHandler(dayOf(viewModel, 12), (slug) => calls.push(slug)), undefined)
  assert.deepEqual(calls, ['forgot-password-x3'])
})
