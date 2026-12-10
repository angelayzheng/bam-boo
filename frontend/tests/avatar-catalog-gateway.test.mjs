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
  { ...payload, avatars: [payload.avatars[0], { ...payload.avatars[0] }] },
  { ...payload, avatars: [{ ...payload.avatars[0], asset_url: '' }] },
  { ...payload, fallback: {} },
  { ...payload, avatars: 'nope' },
]
const mockFetch = (t, handler) => t.mock.method(globalThis, 'fetch', handler)

// prettier-ignore
test('loads and normalizes the avatar catalog', async (t) => {
  const controller = new AbortController()
  mockFetch(t, async (url, options) => { assert.deepEqual([url, options.credentials, options.signal], ['/api/avatars/', 'same-origin', controller.signal]); return Response.json(payload) })
  assert.deepEqual(await avatarCatalogApi.loadCatalog(controller.signal), expected)
})

// prettier-ignore
test('rejects malformed catalog payloads', async (t) => {
  for (const invalid of invalidPayloads) {
    const mock = mockFetch(t, async () => Response.json(invalid))
    await assert.rejects(avatarCatalogApi.loadCatalog(new AbortController().signal), (error) => error instanceof AvatarCatalogError && error.reason === 'invalid' && /unexpected format/.test(error.message))
    mock.mock.restore()
  }
})

// prettier-ignore
test('reports unavailable catalogs and never fetches aborted requests', async (t) => {
  const mock = mockFetch(t, async () => new Response('Unavailable', { status: 503 }))
  await assert.rejects(avatarCatalogApi.loadCatalog(new AbortController().signal), (error) => error instanceof AvatarCatalogError && error.reason === 'unavailable' && /Could not load the avatar catalog/.test(error.message))
  let calls = 0
  mock.mock.mockImplementation(async () => { calls += 1; return Response.json(payload) })
  const controller = new AbortController(); controller.abort()
  await assert.rejects(avatarCatalogApi.loadCatalog(controller.signal), { name: 'AbortError' })
  assert.equal(calls, 0)
})
