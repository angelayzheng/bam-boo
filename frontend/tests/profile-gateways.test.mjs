import assert from 'node:assert/strict'
import test from 'node:test'
import {
  avatarGateway,
  profileGateway,
} from '../src/profile/dataAccessInterface/profileGatewayApi.ts'
import { AvatarUpdateError } from '../src/profile/boundaries/dataAccessInterfaces.ts'

const signal = () => new AbortController().signal
const mockFetch = (t, handler) => t.mock.method(globalThis, 'fetch', handler)

// prettier-ignore
test('profile loads and normalizes progress, rejects malformed payloads, and reports failures', async (t) => {
  const controller = new AbortController()
  const mock = mockFetch(t, async (url, options) => {
    assert.deepEqual([url, options.signal, options.cache], ['/api/users/7/profile/', controller.signal, 'no-store'])
    return Response.json({ user_id: 7, username: 'ada', avatar: 'summer', total_score: 2, completed_challenges: 1, scores: { 'forgot-password-x3': 2 } })
  })
  assert.deepEqual(await profileGateway.loadProfile(7, controller.signal), { userId: 7, username: 'ada', avatar: 'summer', totalScore: 2, completedChallenges: 1, scores: { 'forgot-password-x3': 2 } })
  for (const payload of [{}, { user_id: 7, username: 'ada', avatar: 'summer', total_score: 2 }, { user_id: 7, username: 'ada', avatar: 'summer', total_score: 2, completed_challenges: 1, scores: { demo: '3' } }]) {
    mock.mock.mockImplementation(async () => Response.json(payload))
    await assert.rejects(profileGateway.loadProfile(7, signal()), /unexpected format/)
  }
  mock.mock.mockImplementation(async () => { throw new DOMException('Aborted', 'AbortError') })
  await assert.rejects(profileGateway.loadProfile(7, signal()), { name: 'AbortError' })
  mock.mock.mockImplementation(async () => new Response('', { status: 503 }))
  await assert.rejects(profileGateway.loadProfile(7, signal()), /Could not load your profile/)
})

// prettier-ignore
test('avatar updates send only the avatar with fresh CSRF and parse the profile response', async (t) => {
  const controller = new AbortController()
  const requests = []
  mockFetch(t, async (url, options) => {
    requests.push(url)
    assert.equal(options.credentials, 'same-origin')
    assert.equal(options.signal, controller.signal)
    if (url === '/api/users/auth/csrf/') return Response.json({ csrfToken: 'fresh-token' })
    assert.equal(url, '/api/users/ada/')
    assert.equal(options.method, 'POST')
    assert.equal(options.headers['X-CSRFToken'], 'fresh-token')
    assert.deepEqual(JSON.parse(options.body), { avatar: 'spring' })
    return Response.json({ slug: 'ada', challenge_scores: { demo: 2 }, total_score: 2.0, name: 'Ada', team: '', login_days: [], avatar: 'spring' })
  })
  assert.deepEqual(await avatarGateway.updateAvatar('ada', 'spring', controller.signal), { avatar: 'spring' })
  assert.deepEqual(requests, ['/api/users/auth/csrf/', '/api/users/ada/'])
})

// prettier-ignore
test('avatar updates map status and malformed responses to semantic failures', async (t) => {
  for (const [status, reason] of [[401, 'unauthorized'], [403, 'forbidden'], [400, 'invalid'], [503, 'failed']]) {
    const mock = mockFetch(t, async (url) => (url === '/api/users/auth/csrf/' ? Response.json({ csrfToken: 'token' }) : Response.json({ detail: 'Nope.' }, { status })))
    await assert.rejects(avatarGateway.updateAvatar('ada', 'spring', signal()), (error) => error instanceof AvatarUpdateError && error.reason === reason && /Nope/.test(error.message))
    mock.mock.restore()
  }
  mockFetch(t, async (url) => (url === '/api/users/auth/csrf/' ? Response.json({ csrfToken: 'token' }) : Response.json({ slug: 'ada', avatar: '' })))
  await assert.rejects(avatarGateway.updateAvatar('ada', 'spring', signal()), (error) => error instanceof AvatarUpdateError && error.reason === 'failed' && /unexpected format/.test(error.message))
})
