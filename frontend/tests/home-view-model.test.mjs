import test from 'node:test'
import assert from 'node:assert/strict'
import {
  initialCalendarViewModel,
  toCalendarViewModelFromEntries,
  homeReferenceDate,
  toHomeChallengeViewModel,
  dayClickHandler,
  toWeekdayStreakViewModel,
} from '../src/home/viewModels/homeViewModel.ts'
import { calendarToday } from '../src/entities/calendarEntry.ts'
import { formatChallengeDate } from '../src/viewModels/challengeDatePresenter.ts'

const OCTOBER = { year: 2026, month: 10 }
const dayOf = (vm, number) => vm.days.find((d) => d.day === number)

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

const summary = {
  name: 'Forgot Password x3',
  slug: 'forgot-password-x3',
  challenge_date: '2026-10-15',
  difficulty: 1,
  category: 'account',
}

test('the calendar view model pads a Sunday-first grid and shows server values', () => {
  const month = { year: 2026, month: 10 }
  const entries = [
    {
      date: '2026-10-14',
      status: 'missed',
      stars: null,
      challenge: { ...summary, challenge_date: '2026-10-14' },
    },
    { date: '2026-10-15', status: 'completed', stars: 2, challenge: summary },
  ]

  const vm = toCalendarViewModelFromEntries(month, entries, 3)

  assert.equal(vm.monthLabel, 'October 2026')
  assert.equal(vm.streak, 3)
  assert.equal(vm.days.length, 35) // Oct 1, 2026 is a Thursday: 4 blanks + 31 days
  assert.ok(vm.days.slice(0, 4).every((d) => d.day === null && !d.inMonth))
  assert.equal(vm.days[4].day, 1)
  assert.equal(vm.days[17].missed, true)
  assert.equal(vm.days[17].score, null)
  assert.equal(vm.days[18].day, 15)
  assert.equal(vm.days[18].score, 2)
  assert.equal(vm.days[18].hasChallenge, true)
  assert.equal(vm.days[18].missed, false)
})

test('the initial calendar view model is an empty month with no streak', () => {
  const vm = initialCalendarViewModel('2026-10-15')
  assert.equal(vm.status, 'ready')
  assert.equal(vm.streak, 0)
  assert.ok(
    vm.days
      .filter((d) => d.inMonth)
      .every((d) => !d.hasChallenge && d.score === null),
  )
})

test('entries are placed by date even when unsorted', () => {
  const month = { year: 2026, month: 10 }
  const entries = [
    { date: '2026-10-15', status: 'completed', stars: 3, challenge: summary },
    {
      date: '2026-10-02',
      status: 'missed',
      stars: null,
      challenge: { ...summary, challenge_date: '2026-10-02' },
    },
  ]
  const vm = toCalendarViewModelFromEntries(
    month,
    entries,
    0,
    'ready',
    '',
    '2026-10-15',
  )
  const day = (n) => vm.days.find((d) => d.day === n)
  assert.equal(day(15).score, 3)
  assert.equal(day(15).isToday, true)
  assert.equal(day(2).missed, true)
  assert.equal(day(3).hasChallenge, false)
})

test('a short or empty entry list still renders the whole month', () => {
  const vm = toCalendarViewModelFromEntries({ year: 2026, month: 10 }, [], 0)
  assert.equal(vm.days.filter((d) => d.inMonth).length, 31)
})

const challengeFor = (slug, name, date) => ({
  ...summary,
  slug,
  name,
  challenge_date: date,
})

test('playable days are clickable and carry their slug and label', () => {
  const entries = [
    {
      date: '2026-10-10',
      status: 'missed',
      stars: null,
      challenge: challengeFor('old', 'Old One', '2026-10-10'),
    },
    {
      date: '2026-10-11',
      status: 'completed',
      stars: 2,
      challenge: challengeFor('done', 'Done One', '2026-10-11'),
    },
    {
      date: '2026-10-15',
      status: 'available',
      stars: null,
      challenge: summary,
    },
    {
      date: '2026-10-16',
      status: 'upcoming',
      stars: null,
      challenge: challengeFor('soon', 'Soon One', '2026-10-16'),
    },
  ]

  const vm = toCalendarViewModelFromEntries(
    OCTOBER,
    entries,
    0,
    'ready',
    '',
    '2026-10-15',
  )

  assert.equal(dayOf(vm, 10).clickable, true)
  assert.equal(dayOf(vm, 10).slug, 'old')
  assert.equal(dayOf(vm, 10).label, 'Play Old One, missed on October 10')
  assert.equal(dayOf(vm, 11).clickable, true)
  assert.equal(dayOf(vm, 11).label, 'Replay Done One, 2 of 3 stars, October 11')
  assert.equal(dayOf(vm, 15).clickable, true)
  assert.equal(dayOf(vm, 15).slug, 'forgot-password-x3')
  assert.equal(dayOf(vm, 15).label, 'Start Forgot Password x3, October 15')
  assert.equal(dayOf(vm, 16).clickable, false)
  assert.equal(dayOf(vm, 16).slug, 'soon')
  assert.equal(dayOf(vm, 12).clickable, false)
  assert.equal(dayOf(vm, 12).label, 'October 12')
})

test('blank cells and days without a challenge are never clickable', () => {
  const vm = toCalendarViewModelFromEntries(OCTOBER, [], 0)
  assert.ok(vm.days.every((d) => d.clickable === false))
  assert.ok(vm.days.slice(0, 4).every((d) => d.label === undefined))
})

test('a playable status without a challenge is not clickable', () => {
  const entries = [
    { date: '2026-10-15', status: 'available', stars: null, challenge: null },
  ]
  const vm = toCalendarViewModelFromEntries(OCTOBER, entries, 0)
  assert.equal(dayOf(vm, 15).clickable, false)
})

test("the home challenge card shows today's date, not the challenge's date", () => {
  const vm = toHomeChallengeViewModel(summary)
  assert.equal(vm.dateLabel, formatChallengeDate(calendarToday()))
  assert.notEqual(vm.dateLabel, formatChallengeDate(summary.challenge_date))
  assert.equal(vm.name, 'Forgot Password x3')
  assert.equal(vm.available, true)
})

test("the home challenge card shows today's date when there is no challenge", () => {
  const vm = toHomeChallengeViewModel(null)
  assert.equal(vm.dateLabel, formatChallengeDate(calendarToday()))
  assert.equal(vm.name, null)
  assert.equal(vm.available, false)
})

test('the home reference date is today regardless of the selected challenge', () => {
  assert.equal(homeReferenceDate(summary), calendarToday())
  assert.equal(homeReferenceDate(null), calendarToday())
})

test('clicking a playable day selects its challenge', () => {
  const entries = [
    {
      date: '2026-10-15',
      status: 'available',
      stars: null,
      challenge: summary,
    },
  ]
  const vm = toCalendarViewModelFromEntries(OCTOBER, entries, 0)
  const calls = []
  dayClickHandler(dayOf(vm, 15), (slug) => calls.push(slug))()
  assert.deepEqual(calls, ['forgot-password-x3'])
})

test('upcoming and empty days have no click handler', () => {
  const entries = [
    {
      date: '2026-10-16',
      status: 'upcoming',
      stars: null,
      challenge: challengeFor('soon', 'Soon One', '2026-10-16'),
    },
  ]
  const vm = toCalendarViewModelFromEntries(OCTOBER, entries, 0)
  const calls = []
  assert.equal(
    dayClickHandler(dayOf(vm, 16), (s) => calls.push(s)),
    undefined,
  )
  assert.equal(
    dayClickHandler(dayOf(vm, 12), (s) => calls.push(s)),
    undefined,
  )
  assert.deepEqual(calls, [])
})
