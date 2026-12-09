import assert from 'node:assert/strict'
import test from 'node:test'
import { selectHomeChallenge } from '../src/entities/dailyChallenge.ts'
import { computeStreak } from '../src/entities/challengeStreak.ts'

const summary = (slug, challengeDate) => ({
  name: slug,
  slug,
  challenge_date: challengeDate,
  difficulty: 1,
  category: 'demo',
})

// prettier-ignore
test('streak counts consecutive login days through today or yesterday', () => {
  const cases = [[['2026-11-16', '2026-11-17'], '2026-11-18', 2], [['2026-11-16', '2026-11-17'], '2026-11-19', 0], [[], '2026-11-18', 0], [['2026-11-17', '2026-11-18', '2026-11-18'], '2026-11-18', 2], [['2026-11-19'], '2026-11-18', 0]]
  for (const [days, today, expected] of cases) assert.equal(computeStreak(days, today), expected)
})

// prettier-ignore
test('selectHomeChallenge prefers the demo then falls back to the first', () => {
  const first = summary('first', '2026-11-16')
  const demo = summary('forgot-password-x3', '2026-11-17')
  assert.equal(selectHomeChallenge([first, demo]), demo)
  assert.equal(selectHomeChallenge([first]), first)
  assert.equal(selectHomeChallenge([]), null)
})
