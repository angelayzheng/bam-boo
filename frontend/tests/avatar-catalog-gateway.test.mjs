import assert from 'node:assert/strict'
import test from 'node:test'
import { avatarCatalogApi } from '../src/avatar/dataAccessInterface/avatarCatalogApi.ts'
import { AvatarCatalogError } from '../src/avatar/boundaries/dataAccessInterfaces.ts'

const payload = {
  version: '1',
  default: 'summer',
  avatars: [
    {
      id: 'summer',
      label: 'Fox',
      asset_url: '/static/users/avatars/summer.svg?v=1',
    },
    {
      id: 'spring',
      label: 'Owl',
      asset_url: '/static/users/avatars/owl.svg?v=1',
    },
  ],
  fallback: {
    label: 'Default',
    asset_url: '/static/users/avatars/fallback.svg?v=1',
  },
}

const expected = {
  version: '1',
  defaultAvatarId: 'summer',
  avatars: [
    {
      id: 'summer',
      label: 'Fox',
      assetUrl: '/static/users/avatars/summer.svg?v=1',
    },
    {
      id: 'spring',
      label: 'Owl',
      assetUrl: '/static/users/avatars/owl.svg?v=1',
    },
  ],
  fallback: {
    label: 'Default',
    assetUrl: '/static/users/avatars/fallback.svg?v=1',
  },
}

const invalidPayloads = [
  {},
  { ...payload, version: '' },
  { ...payload, default: 'missing' },
  { ...payload, avatars: [] },
  {
    ...payload,
    avatars: [payload.avatars[0], { ...payload.avatars[0] }],
  },
  {
    ...payload,
    avatars: [{ ...payload.avatars[0], asset_url: '' }],
  },
  { ...payload, fallback: {} },
  { ...payload, avatars: 'nope' },
]

test('loads and normalizes the avatar catalog', async (t) => {
  const signal = new AbortController().signal
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    assert.equal(url, '/api/avatars/')
    assert.equal(options.credentials, 'same-origin')
    assert.equal(options.signal, signal)
    return Response.json(payload)
  })

  assert.deepEqual(await avatarCatalogApi.loadCatalog(signal), expected)
})

test('rejects malformed catalog payloads', async (t) => {
  for (const invalid of invalidPayloads) {
    t.mock.method(globalThis, 'fetch', async () => Response.json(invalid))
    await assert.rejects(
      avatarCatalogApi.loadCatalog(new AbortController().signal),
      (error) =>
        error instanceof AvatarCatalogError &&
        error.reason === 'invalid' &&
        /unexpected format/.test(error.message),
    )
  }
})

test('reports unavailable catalogs without leaking transport details', async (t) => {
  t.mock.method(
    globalThis,
    'fetch',
    async () => new Response('Unavailable', { status: 503 }),
  )
  await assert.rejects(
    avatarCatalogApi.loadCatalog(new AbortController().signal),
    (error) =>
      error instanceof AvatarCatalogError &&
      error.reason === 'unavailable' &&
      /Could not load the avatar catalog/.test(error.message),
  )
})

test('does not fetch when the request is already aborted', async (t) => {
  let calls = 0
  t.mock.method(globalThis, 'fetch', async () => {
    calls += 1
    return Response.json(payload)
  })
  const controller = new AbortController()
  controller.abort()

  await assert.rejects(avatarCatalogApi.loadCatalog(controller.signal), {
    name: 'AbortError',
  })
  assert.equal(calls, 0)
})
