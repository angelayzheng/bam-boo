import assert from 'node:assert/strict'
import test from 'node:test'
import {
  errorAvatarCatalogViewModel,
  initialAvatarCatalogViewModel,
  toAvatarCatalogViewModel,
  toAvatarOptionsViewModel,
  toAvatarViewModel,
} from '../src/viewModels/avatarViewModel.ts'
import { toAvatarPickerViewModel } from '../src/profile/viewModels/avatarPickerViewModel.ts'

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

// prettier-ignore
test('maps a catalog to display-ready avatars and lookup values', () => {
  const viewModel = toAvatarCatalogViewModel(catalog)
  assert.equal(viewModel.status, 'ready')
  assert.deepEqual([viewModel.version, viewModel.defaultAvatarId, viewModel.byId.summer.label], ['1', 'summer', 'Summer'])
  assert.equal(viewModel.byId.autumn.assetUrl, '/static/users/avatars/autumn.svg?v=1')
  assert.deepEqual(viewModel.fallback, { id: null, label: 'Default', assetUrl: '/static/users/avatars/fallback.svg?v=1' })
  assert.deepEqual(toAvatarOptionsViewModel(viewModel), viewModel.avatars)
})

// prettier-ignore
test('resolves known, unknown, and missing IDs and uses a local fallback while loading', () => {
  const viewModel = toAvatarCatalogViewModel(catalog)
  assert.deepEqual(toAvatarViewModel('autumn', viewModel), viewModel.byId.autumn)
  assert.deepEqual(toAvatarViewModel('unicorn', viewModel), viewModel.fallback)
  assert.deepEqual(toAvatarViewModel(null, viewModel), viewModel.fallback)
  assert.deepEqual(toAvatarViewModel(undefined, viewModel), viewModel.fallback)
  const loading = initialAvatarCatalogViewModel()
  assert.equal(loading.status, 'loading')
  assert.deepEqual(loading.fallback, { id: null, label: 'Default', assetUrl: null })
  assert.deepEqual(toAvatarViewModel('summer', loading), { id: 'summer', label: 'Default', assetUrl: null })
})

// prettier-ignore
test('error catalogs expose their message and no avatars', () => {
  const error = errorAvatarCatalogViewModel('catalog unavailable')
  assert.deepEqual([error.status, error.message, error.avatars], ['error', 'catalog unavailable', []])
})

// prettier-ignore
test('picker exposes loading, saving, save errors, catalog retry, and idle states', () => {
  const viewModel = toAvatarCatalogViewModel(catalog)
  const base = { catalog: viewModel, selectedAvatarId: 'summer', saveStatus: 'idle', saveMessage: '' }
  assert.equal(toAvatarPickerViewModel({ ...base, catalog: { ...viewModel, status: 'loading', avatars: [] } }).status, 'loading')
  assert.equal(toAvatarPickerViewModel({ ...base, saveStatus: 'saving' }).status, 'saving')
  assert.deepEqual(toAvatarPickerViewModel({ ...base, saveStatus: 'error', saveMessage: 'Could not save.' }), { status: 'error', selectedAvatarId: 'summer', options: viewModel.avatars, message: 'Could not save.', canRetryCatalog: false })
  assert.deepEqual(toAvatarPickerViewModel({ ...base, catalog: { ...viewModel, status: 'error', message: 'Catalog down.' } }), { status: 'error', selectedAvatarId: 'summer', options: [], message: 'Catalog down.', canRetryCatalog: true })
  assert.deepEqual(toAvatarPickerViewModel(base), { status: 'idle', selectedAvatarId: 'summer', options: viewModel.avatars, message: '', canRetryCatalog: false })
})
