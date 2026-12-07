import assert from 'node:assert/strict'
import test from 'node:test'
import { leaderboardApi } from '../src/home/dataAccessInterface/leaderboardGatewayApi.ts'
import { profileApi } from '../src/home/dataAccessInterface/profileGatewayApi.ts'

const signal = () => new AbortController().signal
const mockFetch = (t, handler) => t.mock.method(globalThis, 'fetch', handler)

// prettier-ignore
test('profile loads scores and login days and rejects malformed payloads', async (t) => {
  const controller = new AbortController()
  const mock = mockFetch(t, async (url, { signal: requestSignal }) => {
    assert.deepEqual([url, requestSignal], ['/api/users/kenny/', controller.signal])
    return Response.json({ challenge_scores: { demo: 3 }, login_days: ['2026-11-17', '2026-11-18'], challenge_days: ['2026-11-18'] })
  })
  assert.deepEqual(await profileApi.loadProgress('kenny', controller.signal), { scores: { demo: 3 }, loginDays: ['2026-11-17', '2026-11-18'], challengeDays: ['2026-11-18'] })
  const invalid = [{}, { challenge_scores: null, login_days: [] }, { challenge_scores: { demo: '3' }, login_days: [] }, { challenge_scores: {}, login_days: '2026-11-18' }, { challenge_scores: {}, login_days: [], challenge_days: '2026-11-18' }]
  for (const payload of invalid) {
    mock.mock.mockImplementation(async () => Response.json(payload))
    await assert.rejects(profileApi.loadProgress('kenny', signal()), /unexpected format/)
  }
})

// prettier-ignore
test('leaderboard loads entries, propagates aborts, and rejects malformed payloads', async (t) => {
  const mock = mockFetch(t, async (url) => { assert.equal(url, '/api/users/leaderboard/'); return Response.json({ leaderboard: [{ user_id: 2, username: 'kenny', avatar: 'summer', total_score: 9 }] }) })
  assert.deepEqual(await leaderboardApi.loadLeaderboard(signal()), [{ userId: 2, username: 'kenny', avatar: 'summer', totalScore: 9 }])
  for (const payload of [{}, { leaderboard: 'nope' }, { leaderboard: [{ user_id: 2, username: 'kenny' }] }]) {
    mock.mock.mockImplementation(async () => Response.json(payload))
    await assert.rejects(leaderboardApi.loadLeaderboard(signal()), /unexpected format/)
  }
  mock.mock.mockImplementation(async () => { throw new DOMException('Aborted', 'AbortError') })
  await assert.rejects(leaderboardApi.loadLeaderboard(signal()), { name: 'AbortError' })
})
