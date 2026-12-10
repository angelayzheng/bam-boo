import assert from 'node:assert/strict'
import test from 'node:test'
import {
  claimEligibility,
  markResultClaimed,
  parseChallengeResult,
  resultOutcomes,
} from '../src/entities/challengeResultSummary.ts'
import { result, user } from './support/fixtures.mjs'

test('parses and normalizes a complete stored result', () => {
  assert.deepEqual(parseChallengeResult(result()), result())
  assert.deepEqual(
    parseChallengeResult(
      result({ toneSimilarity: 2, userId: 'seven', saved: 'yes' }),
    ),
    result({ toneSimilarity: null, userId: null, saved: false }),
  )
})

test('rejects malformed stored results', () => {
  for (const value of [
    null,
    {},
    result({ attemptId: '' }),
    result({ completedAt: '' }),
    result({ toneCorrect: 'yes' }),
    result({ toneTime: -1 }),
    result({ toneSpeedCorrect: null }),
    result({ actionCorrect: 'true' }),
    result({ score: 4 }),
    result({ score: 1.5 }),
    result({ requiredAction: '' }),
    result({ challenge: { slug: 'missing-fields' } }),
  ]) {
    assert.equal(parseChallengeResult(value), null)
  }
})

test('claim eligibility distinguishes loading, guests, saved, and ownership', () => {
  assert.equal(claimEligibility(result(), user, true), 'checking')
  assert.equal(claimEligibility(result(), null, false), 'guest')
  assert.equal(
    claimEligibility(result({ userId: 9 }), user, false),
    'other-account',
  )
  assert.equal(
    claimEligibility(result({ userId: 9, saved: true }), user, false),
    'other-account',
  )
  assert.equal(claimEligibility(result({ saved: true }), user, false), 'saved')
  assert.equal(
    claimEligibility(result({ saved: false }), user, false),
    'claimable',
  )
  assert.equal(
    claimEligibility({ ...result(), score: 9 }, user, false),
    'invalid',
  )
})

test('claiming marks the result with its account and saved state', () => {
  assert.deepEqual(
    markResultClaimed(result({ saved: false }), 7),
    result({ saved: true }),
  )
})

test('result outcomes expose server-graded achievements and stars', () => {
  assert.deepEqual(resultOutcomes(result()), {
    tone: true,
    speed: true,
    action: true,
    stars: 3,
  })
})
