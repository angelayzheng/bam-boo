import assert from 'node:assert/strict'
import test from 'node:test'
import { authApi } from '../src/auth/dataAccessInterface/authGatewayApi.ts'

const user = {
  id: 7,
  username: 'ada',
  email: 'ada@example.com',
  avatar: 'summer',
}
const credentials = { username: 'ada', password: 'River!Quartz7Maple' }
const base = '/api/users/auth/'
const signal = () => new AbortController().signal
const mockFetch = (t, handler) => t.mock.method(globalThis, 'fetch', handler)

// prettier-ignore
test('loadGroups uses session cookies, no caching, and the request signal', async (t) => {
  const controller = new AbortController()
  const groups = [{ id: 3, name: 'Alpha team' }, { id: 8, name: 'Zeta team' }]
  mockFetch(t, async (url, options) => {
    assert.deepEqual([url, options.credentials, options.cache, options.signal], ['/api/users/groups/', 'same-origin', 'no-store', controller.signal])
    return Response.json({ groups })
  })
  assert.deepEqual(await authApi.loadGroups(controller.signal), groups)
})

// prettier-ignore
test('restoreSession covers cookie sessions, missing avatars, anonymous users, and failures', async (t) => {
  const controller = new AbortController()
  const mock = mockFetch(t, async (url, options) => {
    assert.deepEqual([url, options.credentials, options.cache, options.signal], [`${base}me/`, 'same-origin', 'no-store', controller.signal])
    return Response.json({ user, csrfToken: 'token' })
  })
  assert.deepEqual(await authApi.restoreSession(controller.signal), user)
  mock.mock.mockImplementation(async () => Response.json({ user: { id: 7, username: 'ada', email: 'ada@example.com' }, csrfToken: 'token' }))
  assert.deepEqual(await authApi.restoreSession(signal()), { ...user, avatar: '' })
  mock.mock.mockImplementation(async () => Response.json({ detail: 'Authentication required.' }, { status: 401 }))
  assert.equal(await authApi.restoreSession(signal()), null)
  mock.mock.mockImplementation(async () => new Response('Error', { status: 500 }))
  await assert.rejects(authApi.restoreSession(signal()), /Could not connect/)
})

// prettier-ignore
test('signup and login bootstrap CSRF before sending JSON credentials and rotation', async (t) => {
  for (const action of ['signup', 'login']) {
    const requests = []
    const controller = new AbortController()
    const payload = { ...credentials, ...(action === 'signup' ? { email: user.email, group_id: 3 } : {}) }
    const mock = mockFetch(t, async (url, options) => {
      requests.push(url)
      assert.equal(options.credentials, 'same-origin')
      assert.equal(options.signal, controller.signal)
      if (url === `${base}csrf/`) { assert.equal(options.cache, 'no-store'); return Response.json({ csrfToken: 'current-token' }) }
      assert.deepEqual([url, options.method, options.headers['X-CSRFToken'], options.headers['Content-Type']], [`${base}${action}/`, 'POST', 'current-token', 'application/json'])
      assert.deepEqual(JSON.parse(options.body), payload)
      return Response.json({ user, csrfToken: 'rotated-token' })
    })
    assert.deepEqual(await authApi.authenticate(action, payload, controller.signal), user)
    assert.deepEqual(requests, [`${base}csrf/`, `${base}${action}/`])
    mock.mock.restore()
  }
})

// prettier-ignore
test('logout acquires a fresh CSRF token after login rotates the secret', async (t) => {
  let token = 'before-login'
  const actions = []
  mockFetch(t, async (url, options) => {
    assert.equal(options.credentials, 'same-origin')
    if (url === `${base}csrf/`) return Response.json({ csrfToken: token })
    assert.equal(options.headers['X-CSRFToken'], token)
    actions.push(url)
    if (url === `${base}login/`) { token = 'after-login'; return Response.json({ user, csrfToken: token }) }
    assert.deepEqual([url, options.method], [`${base}logout/`, 'POST'])
    return Response.json({ detail: 'Logged out.' })
  })
  await authApi.authenticate('login', credentials)
  await authApi.logout()
  assert.deepEqual(actions, [`${base}login/`, `${base}logout/`])
})

// prettier-ignore
test('server validation, invalid credentials, and HTML CSRF failures give useful errors', async (t) => {
  let response = Response.json({ errors: { username: ['That username is taken.'], password: ['Too common.'] } }, { status: 400 })
  const mock = mockFetch(t, async (url) => (url === `${base}csrf/` ? Response.json({ csrfToken: 'token' }) : response))
  await assert.rejects(authApi.authenticate('signup', credentials), /That username is taken. Too common./)
  response = Response.json({ detail: 'Invalid username or password.' }, { status: 401 })
  await assert.rejects(authApi.authenticate('login', credentials), /Invalid username or password/)
  response = new Response('<html>Forbidden</html>', { status: 403 })
  await assert.rejects(authApi.logout(), /security token expired/)
  mock.mock.restore()
})

// prettier-ignore
test('a failed CSRF bootstrap prevents the mutation and an aborted session preserves cancellation', async (t) => {
  const requests = []
  mockFetch(t, async (url) => { requests.push(url); return new Response('Unavailable', { status: 503 }) })
  await assert.rejects(authApi.authenticate('login', credentials), /Could not connect/)
  assert.deepEqual(requests, [`${base}csrf/`])
  const controller = new AbortController(); controller.abort()
  mockFetch(t, async (_url, { signal: requestSignal }) => { requestSignal.throwIfAborted() })
  await assert.rejects(authApi.restoreSession(controller.signal), { name: 'AbortError' })
})
