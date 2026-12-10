import assert from 'node:assert/strict'
import test from 'node:test'
import { LoadLeaderboardInteractor } from '../src/home/useCases/loadLeaderboard/loadLeaderboardInteractor.ts'
import { LoadLeaderboardPresenter } from '../src/home/useCases/loadLeaderboard/loadLeaderboardPresenter.ts'
import { LoadTodayChallengeInteractor } from '../src/home/useCases/loadTodayChallenge/loadTodayChallengeInteractor.ts'

const summary = (slug, challengeDate) => ({
  name: slug,
  slug,
  challenge_date: challengeDate,
  difficulty: 1,
  category: 'demo',
})

// prettier-ignore
test('loadTodayChallenge presents the selected summary', () => {
  const outputs = []
  const first = summary('first', '2026-11-16')
  const demo = summary('forgot-password-x3', '2026-11-17')
  new LoadTodayChallengeInteractor({ present: (output) => outputs.push(output) }).execute({ summaries: [first, demo] })
  assert.deepEqual(outputs, [{ challenge: demo }])
})

// prettier-ignore
test('loadLeaderboard presents ranked entries with the current user and errors', async () => {
  const views = []
  await new LoadLeaderboardInteractor({ async loadLeaderboard() { return [{ userId: 1, username: 'high', avatar: 'summer', totalScore: 9 }, { userId: 2, username: 'you', avatar: 'spring', totalScore: 5 }] } }, new LoadLeaderboardPresenter((view) => views.push(view))).execute({ currentUserId: 2, signal: new AbortController().signal })
  assert.deepEqual(views, [{ status: 'ready', entries: [{ rank: 1, name: 'high', avatar: 'summer', points: 9, isYou: false }, { rank: 2, name: 'you', avatar: 'spring', points: 5, isYou: true }], message: '' }])
  const failed = []
  await new LoadLeaderboardInteractor({ async loadLeaderboard() { throw new Error('leaderboard unavailable') } }, new LoadLeaderboardPresenter((view) => failed.push(view))).execute({ currentUserId: null, signal: new AbortController().signal })
  assert.deepEqual(failed, [{ status: 'error', entries: [], message: 'leaderboard unavailable' }])
  const aborted = new AbortController(); aborted.abort()
  await new LoadLeaderboardInteractor({ async loadLeaderboard() { assert.fail('should not load an aborted leaderboard') } }, { present: () => assert.fail('presenter should not run') }).execute({ currentUserId: null, signal: aborted.signal })
})
