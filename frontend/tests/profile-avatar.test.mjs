import assert from 'node:assert/strict'
import test from 'node:test'
import { AvatarUpdateError } from '../src/profile/boundaries/dataAccessInterfaces.ts'
import { toAvatarPickerViewModel } from '../src/profile/viewModels/avatarPickerViewModel.ts'
import { UpdateAvatarInteractor } from '../src/profile/useCases/updateAvatar/updateAvatarInteractor.ts'
import { UpdateAvatarPresenter } from '../src/profile/useCases/updateAvatar/updateAvatarPresenter.ts'
import { toAvatarCatalogViewModel } from '../src/viewModels/avatarViewModel.ts'

const catalog = toAvatarCatalogViewModel({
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
    label: 'Default',
    assetUrl: '/static/users/avatars/fallback.svg?v=1',
  },
})

const recorder = () => {
  const outputs = []
  return {
    outputs,
    boundary: {
      present(output) {
        outputs.push(output)
      },
    },
  }
}

test('updateAvatar presents the server-confirmed avatar', async () => {
  const { outputs, boundary } = recorder()
  const calls = []
  const interactor = new UpdateAvatarInteractor(
    {
      async updateAvatar(username, avatarId, signal) {
        calls.push({ username, avatarId, signal })
        return { avatar: 'owl' }
      },
    },
    boundary,
  )
  const signal = new AbortController().signal

  await interactor.execute({ username: 'ada', avatarId: 'owl', signal })

  assert.deepEqual(calls, [{ username: 'ada', avatarId: 'owl', signal }])
  assert.deepEqual(outputs, [{ status: 'ready', avatar: 'owl' }])
})

test('updateAvatar preserves semantic failures and rejects empty choices', async () => {
  const unauthorized = recorder()
  const interactor = new UpdateAvatarInteractor(
    {
      async updateAvatar() {
        throw new AvatarUpdateError('Your session expired.', 'unauthorized')
      },
    },
    unauthorized.boundary,
  )
  await interactor.execute({
    username: 'ada',
    avatarId: 'owl',
    signal: new AbortController().signal,
  })
  assert.deepEqual(unauthorized.outputs, [
    {
      status: 'error',
      reason: 'unauthorized',
      message: 'Your session expired.',
    },
  ])

  let calls = 0
  const invalid = recorder()
  const invalidInteractor = new UpdateAvatarInteractor(
    {
      async updateAvatar() {
        calls += 1
        return { avatar: 'owl' }
      },
    },
    invalid.boundary,
  )
  await invalidInteractor.execute({
    username: 'ada',
    avatarId: '',
    signal: new AbortController().signal,
  })
  assert.equal(calls, 0)
  assert.equal(invalid.outputs[0].status, 'error')
  assert.equal(invalid.outputs[0].reason, 'invalid')
})

test('updateAvatar normalizes unknown failures and skips aborted requests', async () => {
  const failed = recorder()
  await new UpdateAvatarInteractor(
    {
      async updateAvatar() {
        throw 'boom'
      },
    },
    failed.boundary,
  ).execute({
    username: 'ada',
    avatarId: 'owl',
    signal: new AbortController().signal,
  })
  assert.deepEqual(failed.outputs, [
    {
      status: 'error',
      reason: 'failed',
      message: 'Could not save your avatar.',
    },
  ])

  const aborted = recorder()
  const controller = new AbortController()
  controller.abort()
  await new UpdateAvatarInteractor(
    {
      async updateAvatar() {
        assert.fail('should not update an aborted avatar')
      },
    },
    aborted.boundary,
  ).execute({
    username: 'ada',
    avatarId: 'owl',
    signal: controller.signal,
  })
  assert.equal(aborted.outputs.length, 0)
})

test('the update presenter maps semantic output to display state', () => {
  const viewModels = []
  const presenter = new UpdateAvatarPresenter((viewModel) =>
    viewModels.push(viewModel),
  )

  presenter.present({ status: 'ready', avatar: 'owl' })
  presenter.present({
    status: 'error',
    reason: 'forbidden',
    message: 'Nope.',
  })

  assert.deepEqual(viewModels, [
    {
      status: 'ready',
      avatarId: 'owl',
      reason: null,
      message: '',
    },
    {
      status: 'error',
      avatarId: null,
      reason: 'forbidden',
      message: 'Nope.',
    },
  ])
})

test('the picker view model exposes loading, saving, save errors, and catalog retry', () => {
  assert.equal(
    toAvatarPickerViewModel({
      catalog: { ...catalog, status: 'loading', avatars: [] },
      selectedAvatarId: 'fox',
      saveStatus: 'idle',
      saveMessage: '',
    }).status,
    'loading',
  )
  assert.equal(
    toAvatarPickerViewModel({
      catalog,
      selectedAvatarId: 'fox',
      saveStatus: 'saving',
      saveMessage: '',
    }).status,
    'saving',
  )
  assert.deepEqual(
    toAvatarPickerViewModel({
      catalog,
      selectedAvatarId: 'fox',
      saveStatus: 'error',
      saveMessage: 'Could not save.',
    }),
    {
      status: 'error',
      selectedAvatarId: 'fox',
      options: catalog.avatars,
      message: 'Could not save.',
      canRetryCatalog: false,
    },
  )
  assert.deepEqual(
    toAvatarPickerViewModel({
      catalog: { ...catalog, status: 'error', message: 'Catalog down.' },
      selectedAvatarId: 'fox',
      saveStatus: 'idle',
      saveMessage: '',
    }),
    {
      status: 'error',
      selectedAvatarId: 'fox',
      options: [],
      message: 'Catalog down.',
      canRetryCatalog: true,
    },
  )
})
