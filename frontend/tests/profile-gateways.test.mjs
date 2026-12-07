import assert from 'node:assert/strict'
import test from 'node:test'
import {
  avatarGateway,
  profileGateway,
} from '../src/profile/dataAccessInterface/profileGatewayApi.ts'
import { AvatarUpdateError } from '../src/profile/boundaries/dataAccessInterfaces.ts'

test('profile loads and normalizes the signed-in account progress', async (t) => {
  const signal = new AbortController().signal
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(url, '/api/users/7/profile/')
    assert.equal(options.signal, signal)
    assert.equal(options.cache, 'no-store')
    return Response.json({
      user_id: 7,
      username: 'ada',
      avatar: 'summer',
      total_score: 2,
      completed_challenges: 1,
      scores: { 'forgot-password-x3': 2 },
    })
  })

  assert.deepEqual(await profileGateway.loadProfile(7, signal), {
    userId: 7,
    username: 'ada',
    avatar: 'summer',
    totalScore: 2,
    completedChallenges: 1,
    scores: { 'forgot-password-x3': 2 },
  })
})

test('profile rejects malformed payloads', async (t) => {
  for (const payload of [
    {},
    { user_id: 7, username: 'ada', avatar: 'summer', total_score: 2 },
    {
      user_id: 7,
      username: 'ada',
      avatar: 'summer',
      total_score: 2,
      completed_challenges: 1,
      scores: { demo: '3' },
    },
  ]) {
    t.mock.method(globalThis, 'fetch', async () => Response.json(payload))
    await assert.rejects(
      profileGateway.loadProfile(7, new AbortController().signal),
      /unexpected format/,
    )
  }
})

test('profile propagates abort errors', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => {
    throw new DOMException('Aborted', 'AbortError')
  })

  await assert.rejects(
    profileGateway.loadProfile(7, new AbortController().signal),
    { name: 'AbortError' },
  )
})

test('profile reports backend failures', async (t) => {
  t.mock.method(
    globalThis,
    'fetch',
    async () => new Response('', { status: 503 }),
  )
  await assert.rejects(
    profileGateway.loadProfile(7, new AbortController().signal),
    /Could not load your profile/,
  )
})

test('avatar updates send only the avatar with fresh CSRF and parse the profile response', async (t) => {
  const signal = new AbortController().signal
  const requests = []
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    requests.push(url)
    assert.equal(options.credentials, 'same-origin')
    assert.equal(options.signal, signal)
    if (url === '/api/users/auth/csrf/') {
      return Response.json({ csrfToken: 'fresh-token' })
    }
    assert.equal(url, '/api/users/ada/')
    assert.equal(options.method, 'POST')
    assert.equal(options.headers['X-CSRFToken'], 'fresh-token')
    assert.deepEqual(JSON.parse(options.body), { avatar: 'spring' })
    return Response.json({
      slug: 'ada',
      challenge_scores: { demo: 2 },
      total_score: 2.0,
      name: 'Ada',
      team: '',
      login_days: [],
      avatar: 'spring',
    })
  })

  assert.deepEqual(await avatarGateway.updateAvatar('ada', 'spring', signal), {
    avatar: 'spring',
  })
  assert.deepEqual(requests, ['/api/users/auth/csrf/', '/api/users/ada/'])
})

test('avatar updates map status failures to semantic reasons', async (t) => {
  for (const [status, reason] of [
    [401, 'unauthorized'],
    [403, 'forbidden'],
    [400, 'invalid'],
    [503, 'failed'],
  ]) {
    t.mock.method(globalThis, 'fetch', async (url) => {
      if (url === '/api/users/auth/csrf/') {
        return Response.json({ csrfToken: 'token' })
      }
      return Response.json({ detail: 'Nope.' }, { status })
    })
    await assert.rejects(
      avatarGateway.updateAvatar('ada', 'spring', new AbortController().signal),
      (error) =>
        error instanceof AvatarUpdateError &&
        error.reason === reason &&
        /Nope/.test(error.message),
    )
  }
})

test('avatar updates reject malformed success responses', async (t) => {
  t.mock.method(globalThis, 'fetch', async (url) => {
    if (url === '/api/users/auth/csrf/') {
      return Response.json({ csrfToken: 'token' })
    }
    return Response.json({ slug: 'ada', avatar: '' })
  })
  await assert.rejects(
    avatarGateway.updateAvatar('ada', 'spring', new AbortController().signal),
    (error) =>
      error instanceof AvatarUpdateError &&
      error.reason === 'failed' &&
      /unexpected format/.test(error.message),
  )
})
