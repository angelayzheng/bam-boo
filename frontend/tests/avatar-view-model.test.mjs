import assert from 'node:assert/strict'
import test from 'node:test'
import {
  errorAvatarCatalogViewModel,
  initialAvatarCatalogViewModel,
  toAvatarCatalogViewModel,
  toAvatarOptionsViewModel,
  toAvatarViewModel,
} from '../src/viewModels/avatarViewModel.ts'

const catalog = {
  version: '1',
  defaultAvatarId: 'fox',
  avatars: [
    {
      id: 'fox',
      label: 'Fox',
      assetUrl: '/static/users/avatars/fox.svg?v=1',
    },
    {
      id: 'owl',
      label: 'Owl',
      assetUrl: '/static/users/avatars/owl.svg?v=1',
    },
  ],
  fallback: {
    label: 'Avatar',
    assetUrl: '/static/users/avatars/fallback.svg?v=1',
  },
}

test('maps a catalog to display-ready avatars and lookup values', () => {
  const viewModel = toAvatarCatalogViewModel(catalog)

  assert.equal(viewModel.status, 'ready')
  assert.equal(viewModel.version, '1')
  assert.equal(viewModel.defaultAvatarId, 'fox')
  assert.equal(viewModel.byId.fox.label, 'Fox')
  assert.equal(viewModel.byId.owl.assetUrl, '/static/users/avatars/owl.svg?v=1')
  assert.deepEqual(viewModel.fallback, {
    id: null,
    label: 'Avatar',
    assetUrl: '/static/users/avatars/fallback.svg?v=1',
  })
  assert.deepEqual(toAvatarOptionsViewModel(viewModel), viewModel.avatars)
})

test('resolves known, unknown, and missing avatar IDs safely', () => {
  const viewModel = toAvatarCatalogViewModel(catalog)

  assert.deepEqual(toAvatarViewModel('owl', viewModel), viewModel.byId.owl)
  assert.deepEqual(toAvatarViewModel('unicorn', viewModel), {
    id: 'unicorn',
    label: 'Avatar',
    assetUrl: null,
  })
  assert.deepEqual(toAvatarViewModel(null, viewModel), viewModel.fallback)
  assert.deepEqual(toAvatarViewModel(undefined, viewModel), viewModel.fallback)
})

test('loading and error catalogs use the local fallback without assets', () => {
  const loading = initialAvatarCatalogViewModel()
  assert.equal(loading.status, 'loading')
  assert.deepEqual(loading.fallback, {
    id: null,
    label: 'Avatar',
    assetUrl: null,
  })
  assert.deepEqual(toAvatarViewModel('fox', loading), {
    id: 'fox',
    label: 'Avatar',
    assetUrl: null,
  })

  const error = errorAvatarCatalogViewModel('catalog unavailable')
  assert.equal(error.status, 'error')
  assert.equal(error.message, 'catalog unavailable')
  assert.deepEqual(error.avatars, [])
})
