import assert from 'node:assert/strict'
import test from 'node:test'
import { resultClaimApi } from '../src/results/dataAccessInterface/resultClaimGatewayApi.ts'
import { ResultClaimError } from '../src/results/boundaries/dataAccessInterfaces.ts'

const basePath = '/api/users/auth/'
const attemptId = 'attempt-1'
const claimResponse = { total_score: 3 }

test('claiming sends only the attempt id with session cookies and CSRF', async (t) => {
  const signal = new AbortController().signal
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(options.credentials, 'same-origin')
    assert.equal(options.signal, signal)
    if (url === `${basePath}csrf/`) {
      return Response.json({ csrfToken: 'fresh-token' })
    }
    assert.equal(url, '/api/users/me/scores/forgot-password-x3/')
    assert.equal(options.method, 'POST')
    assert.equal(options.headers['Content-Type'], 'application/json')
    assert.equal(options.headers['X-CSRFToken'], 'fresh-token')
    assert.deepEqual(JSON.parse(options.body), { attempt_id: attemptId })
    return Response.json(claimResponse)
  })
  assert.deepEqual(
    await resultClaimApi.claimAttempt(attemptId, 'forgot-password-x3', signal),
    claimResponse,
  )
})

test('a failed CSRF bootstrap prevents the claim request', async (t) => {
  let posts = 0
  t.mock.method(globalThis, 'fetch', async (url) => {
    if (url === `${basePath}csrf/`) {
      return new Response('Unavailable', { status: 503 })
    }
    posts += 1
    return Response.json(claimResponse)
  })
  await assert.rejects(
    resultClaimApi.claimAttempt(
      attemptId,
      'forgot-password-x3',
      new AbortController().signal,
    ),
    /Could not notify|Could not connect|Could not save/,
  )
  assert.equal(posts, 0)
})

const failures = [
  [
    'an expired login is reported as unauthorized',
    () =>
      Response.json({ detail: 'Authentication required.' }, { status: 401 }),
    (error) =>
      error instanceof ResultClaimError &&
      error.reason === 'unauthorized' &&
      /Authentication required/.test(error.message),
  ],
  [
    'other claim failures are retryable failures',
    () => new Response('Unavailable', { status: 503 }),
    (error) =>
      error instanceof ResultClaimError &&
      error.reason === 'failed' &&
      /Could not notify|Could not connect|Could not save/.test(error.message),
  ],
]

for (const [name, failureResponse, verify] of failures) {
  test(name, async (t) => {
    t.mock.method(globalThis, 'fetch', async (url) => {
      if (url === `${basePath}csrf/`) {
        return Response.json({ csrfToken: 'token' })
      }
      return failureResponse()
    })
    await assert.rejects(
      resultClaimApi.claimAttempt(
        attemptId,
        'forgot-password-x3',
        new AbortController().signal,
      ),
      verify,
    )
  })
}
