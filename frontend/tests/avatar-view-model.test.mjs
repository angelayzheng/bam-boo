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
  defaultAvatarId: 'summer',
  avatars: [
    {
      id: 'summer',
      label: 'Summer',
      assetUrl: '/static/users/avatars/summer.svg?v=1',
    },
    {
      id: 'autumn',
      label: 'Autumn',
      assetUrl: '/static/users/avatars/autumn.svg?v=1',
    },
  ],
  fallback: {
    label: 'Default',
    assetUrl: '/static/users/avatars/fallback.svg?v=1',
  },
}

test('maps a catalog to display-ready avatars and lookup values', () => {
  const viewModel = toAvatarCatalogViewModel(catalog)

  assert.equal(viewModel.status, 'ready')
  assert.equal(viewModel.version, '1')
  assert.equal(viewModel.defaultAvatarId, 'summer')
  assert.equal(viewModel.byId.summer.label, 'Summer')
  assert.equal(
    viewModel.byId.autumn.assetUrl,
    '/static/users/avatars/autumn.svg?v=1',
  )
  assert.deepEqual(viewModel.fallback, {
    id: null,
    label: 'Default',
    assetUrl: '/static/users/avatars/fallback.svg?v=1',
  })
  assert.deepEqual(toAvatarOptionsViewModel(viewModel), viewModel.avatars)
})

test('resolves known, unknown, and missing avatar IDs safely', () => {
  const viewModel = toAvatarCatalogViewModel(catalog)

  assert.deepEqual(
    toAvatarViewModel('autumn', viewModel),
    viewModel.byId.autumn,
  )
  assert.deepEqual(toAvatarViewModel('unicorn', viewModel), viewModel.fallback)
  assert.deepEqual(toAvatarViewModel(null, viewModel), viewModel.fallback)
  assert.deepEqual(toAvatarViewModel(undefined, viewModel), viewModel.fallback)
})

test('loading and error catalogs use the local fallback without assets', () => {
  const loading = initialAvatarCatalogViewModel()
  assert.equal(loading.status, 'loading')
  assert.deepEqual(loading.fallback, {
    id: null,
    label: 'Default',
    assetUrl: null,
  })
  assert.deepEqual(toAvatarViewModel('summer', loading), {
    id: 'summer',
    label: 'Default',
    assetUrl: null,
  })

  const error = errorAvatarCatalogViewModel('catalog unavailable')
  assert.equal(error.status, 'error')
  assert.equal(error.message, 'catalog unavailable')
  assert.deepEqual(error.avatars, [])
})
