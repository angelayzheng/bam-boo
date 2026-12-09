import assert from 'node:assert/strict'
import test from 'node:test'
import { completedSnapshot, snapshot, turn } from './support/fixtures.mjs'
import { attemptApi } from '../src/challenge/dataAccessInterface/attemptGatewayApi.ts'

const origin = 'http://localhost:5173'
const csrfUrl = '/api/users/auth/csrf/'
const media = (id) => `${origin}/media/${id}.txt`

const rawTurn = (id, type) => ({
  id,
  type,
  transcript_url: `media/${id}.txt`,
  audio_url: `media/${id}.mp3`,
})

const rawSnapshot = (overrides = {}) => ({
  attempt_id: 'attempt-1',
  stage: 'tone',
  challenge: snapshot().challenge,
  opening: rawTurn('c1', 'question'),
  conversation: [],
  choices: [],
  ...overrides,
})

const transcript = (text) =>
  new Response(text, { headers: { 'content-type': 'text/plain' } })
const csrf = () => Response.json({ csrfToken: 'fresh-token' })

function mockBrowser(t) {
  const originalWindow = globalThis.window
  globalThis.window = { location: { origin } }
  t.after(() => {
    globalThis.window = originalWindow
  })
}

function assertCsrf(url, options, signal) {
  assert.equal(url, csrfUrl)
  assert.equal(options.credentials, 'same-origin')
  assert.equal(options.cache, 'no-store')
  assert.equal(options.signal, signal)
}

function assertPost(options, signal) {
  assert.equal(options.method, 'POST')
  assert.equal(options.credentials, 'same-origin')
  assert.equal(options.signal, signal)
  assert.equal(options.headers['Content-Type'], 'application/json')
  assert.equal(options.headers['X-CSRFToken'], 'fresh-token')
}

function mockApi(
  t,
  { signal, path, body, response, texts = { c1: 'Opening', a1: 'Reply' } },
) {
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    if (url === csrfUrl) {
      assertCsrf(url, options, signal)
      return csrf()
    }
    if (url.startsWith(`${origin}/media/`)) {
      const id = url.slice(`${origin}/media/`.length, -4)
      assert.equal(options.signal, signal)
      return transcript(texts[id])
    }
    assert.equal(url, path)
    assertPost(options, signal)
    assert.equal(options.body, JSON.stringify(body))
    return Response.json(response)
  })
}

test('starting a metadata-only challenge loads its public summary', async (t) => {
  mockBrowser(t)
  const { challenge } = snapshot()
  const signal = new AbortController().signal
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    if (url === csrfUrl) return csrf()
    if (url === `/api/challenges/${challenge.slug}/attempts/`) {
      assertPost(options, signal)
      return Response.json({ detail: 'Unavailable.' }, { status: 409 })
    }
    assert.equal(url, `/api/challenges/${challenge.slug}/`)
    assert.equal(options.signal, signal)
    return Response.json(challenge)
  })
  assert.deepEqual(await attemptApi.start(challenge.slug, signal), {
    stage: 'unimplemented',
    challenge,
  })
})

const apiTurn = (id, type, text) => ({
  ...turn(id, type, text),
  transcriptUrl: media(id),
  audioUrl: `${origin}/media/${id}.mp3`,
})
const apiSnapshot = (overrides = {}) =>
  snapshot({ opening: apiTurn('c1', 'question', 'Opening'), ...overrides })
const hydrated = [
  apiTurn('c1', 'question', 'Opening'),
  apiTurn('a1', 'response', 'Reply'),
]
const rawConversation = [rawTurn('c1', 'question'), rawTurn('a1', 'response')]

const transitions = [
  [
    'start',
    '/api/challenges/forgot-password-x3/attempts/',
    {},
    (signal) => attemptApi.start('forgot-password-x3', signal),
    rawSnapshot(),
    { c1: ' Customer opening\n' },
    apiSnapshot({ opening: apiTurn('c1', 'question', 'Customer opening') }),
  ],
  [
    'tone submission',
    '/api/attempts/attempt-1/tone/',
    { answer: 'calm' },
    (signal) => attemptApi.submitTone('attempt-1', 'calm', signal),
    rawSnapshot({
      stage: 'conversation',
      conversation: [rawTurn('c1', 'question')],
      choices: [{ ...rawTurn('a1', 'response'), choice_id: '0' }],
      tone_correct: true,
    }),
    undefined,
    apiSnapshot({
      stage: 'conversation',
      conversation: [hydrated[0]],
      choices: [{ ...hydrated[1], choiceId: '0' }],
      toneCorrect: true,
    }),
  ],
  [
    'choice submission',
    '/api/attempts/attempt-1/choices/',
    { choice_id: '0' },
    (signal) => attemptApi.chooseResponse('attempt-1', '0', signal),
    rawSnapshot({ stage: 'conversation', conversation: rawConversation }),
    undefined,
    apiSnapshot({ stage: 'conversation', conversation: hydrated }),
  ],
  [
    'continue',
    '/api/attempts/attempt-1/continue/',
    {},
    (signal) => attemptApi.continueConversation('attempt-1', signal),
    rawSnapshot({ stage: 'action', conversation: rawConversation }),
    undefined,
    apiSnapshot({ stage: 'action', conversation: hydrated }),
  ],
  [
    'action submission',
    '/api/attempts/attempt-1/action/',
    { answer: 'reset password' },
    (signal) => attemptApi.submitAction('attempt-1', 'reset password', signal),
    rawSnapshot({
      stage: 'completed',
      conversation: rawConversation,
      tone_correct: true,
      tone_time: 6,
      tone_speed_correct: true,
      tone_similarity: 0.8,
      action_correct: true,
      score: 3,
      required_action: 'reset password',
      completed_at: '2026-11-11T12:00:00+00:00',
    }),
    undefined,
    completedSnapshot({ opening: hydrated[0], conversation: hydrated }),
  ],
]

for (const [name, path, body, call, response, texts, expected] of transitions) {
  test(`${name} uses its endpoint and maps the snapshot`, async (t) => {
    mockBrowser(t)
    const signal = new AbortController().signal
    mockApi(t, { signal, path, body, response, texts })
    assert.deepEqual(await call(signal), expected)
  })
}

test('load uses the attempt endpoint and treats 404 and 403 as stale', async (t) => {
  mockBrowser(t)
  const signal = new AbortController().signal
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    if (url === media('c1')) return transcript('Opening')
    assert.equal(url, '/api/attempts/attempt-1/')
    assert.equal(options.method, undefined)
    assert.equal(options.signal, signal)
    return Response.json(
      rawSnapshot({
        stage: 'action',
        conversation: [rawTurn('c1', 'question')],
      }),
    )
  })
  const loaded = await attemptApi.load('attempt-1', signal)
  assert.equal(loaded.stage, 'action')
  assert.equal(loaded.conversation[0].text, 'Opening')

  for (const status of [404, 403]) {
    t.mock.restoreAll()
    t.mock.method(globalThis, 'fetch', async () =>
      Response.json({ detail: 'Unavailable.' }, { status }),
    )
    assert.equal(await attemptApi.load('attempt-1', signal), null)
  }
})

const statusFailures = [
  ['tone', 422, /Tone not recognized. Try another word or phrase./],
  ['tone', 404, /This attempt is no longer available. Reload the challenge./],
  ['tone', 403, /This attempt belongs to another account./],
  ['tone', 409, /This attempt has already moved on. Reload the challenge./],
  ['tone', 503, /Tone scoring is unavailable. Please try again./],
  ['choice', 404, /This attempt is no longer available./],
  ['continue', 403, /This attempt belongs to another account./],
  ['action', 409, /This attempt has already completed. Check your results./],
]

const statusCall = {
  tone: (signal) => attemptApi.submitTone('attempt-1', 'calm', signal),
  choice: (signal) => attemptApi.chooseResponse('attempt-1', '0', signal),
  continue: (signal) => attemptApi.continueConversation('attempt-1', signal),
  action: (signal) => attemptApi.submitAction('attempt-1', 'reset', signal),
}

test('gateway statuses map to user-facing failures', async (t) => {
  mockBrowser(t)
  for (const [operation, status, message] of statusFailures) {
    t.mock.method(globalThis, 'fetch', async (url) => {
      if (url === csrfUrl) return csrf()
      return Response.json({ detail: 'Failure.' }, { status })
    })
    await assert.rejects(
      statusCall[operation](new AbortController().signal),
      message,
    )
    t.mock.restoreAll()
  }
})

test('a failed CSRF bootstrap prevents the attempt mutation', async (t) => {
  mockBrowser(t)
  let posts = 0
  t.mock.method(globalThis, 'fetch', async (url) => {
    if (url === csrfUrl) return new Response('Unavailable', { status: 503 })
    posts += 1
    return Response.json(rawSnapshot())
  })
  await assert.rejects(
    attemptApi.submitTone('attempt-1', 'calm', new AbortController().signal),
    /The challenge could not be updated/,
  )
  assert.equal(posts, 0)
})

test('missing transcripts reject instead of rendering fake text', async (t) => {
  mockBrowser(t)
  t.mock.method(globalThis, 'fetch', async (url) => {
    if (url === csrfUrl) return csrf()
    if (url === '/api/challenges/forgot-password-x3/attempts/') {
      return Response.json(rawSnapshot())
    }
    return new Response('<html>App shell</html>', {
      headers: { 'content-type': 'text/html' },
    })
  })
  await assert.rejects(
    attemptApi.start('forgot-password-x3', new AbortController().signal),
    /transcript is missing/,
  )
})
