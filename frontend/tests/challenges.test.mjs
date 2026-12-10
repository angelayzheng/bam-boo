import assert from 'node:assert/strict'
import test from 'node:test'
import { loadChallengeSummaries } from '../src/challenge/dataAccessInterface/challengeGatewayApi.ts'

const demo = {
  name: 'Forgot Password x3',
  slug: 'forgot-password-x3',
  challenge_date: '2026-10-15',
  difficulty: 1,
  category: 'account',
}

// prettier-ignore
test('summaries load from the challenge list with session cookies and no caching', async (t) => {
  const controller = new AbortController()
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.deepEqual([url, options.credentials, options.cache, options.signal], ['/api/challenges/', 'same-origin', 'no-store', controller.signal])
    return Response.json({ challenges: [demo] })
  })
  assert.deepEqual(await loadChallengeSummaries(controller.signal), [demo])
})

// prettier-ignore
test('a backend failure surfaces as a load error', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => new Response('Error', { status: 500 }))
  await assert.rejects(loadChallengeSummaries(new AbortController().signal), /Django backend/)
})
