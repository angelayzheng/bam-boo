import assert from 'node:assert/strict'
import test from 'node:test'
import { buildUserProfileProgress } from '../src/entities/userProfileProgress.ts'

const summary = (slug, name, challengeDate) => ({
  name,
  slug,
  challenge_date: challengeDate,
  difficulty: 1,
  category: 'demo',
})

// prettier-ignore
test('joins known scores with challenge metadata and keeps unknown scores', () => {
  assert.deepEqual(buildUserProfileProgress({ totalScore: 5, completedChallenges: 2, scores: { demo: 3, unknown: 2 } }, [summary('demo', 'Demo challenge', '2026-11-17')]), { totalScore: 5, completedChallenges: 2, scores: [{ slug: 'demo', name: 'Demo challenge', challengeDate: '2026-11-17', score: 3 }, { slug: 'unknown', name: 'Challenge unknown', challengeDate: null, score: 2 }] })
  assert.deepEqual(buildUserProfileProgress({ totalScore: 0, completedChallenges: 0, scores: {} }, []).scores, [])
})
