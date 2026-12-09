import assert from 'node:assert/strict'
import test from 'node:test'
import { AvatarUpdateError } from '../src/profile/boundaries/dataAccessInterfaces.ts'
import { UpdateAvatarInteractor } from '../src/profile/useCases/updateAvatar/updateAvatarInteractor.ts'
import { UpdateAvatarPresenter } from '../src/profile/useCases/updateAvatar/updateAvatarPresenter.ts'
import { LoadAvatarCatalogInteractor } from '../src/avatar/useCases/loadAvatarCatalog/loadAvatarCatalogInteractor.ts'
import { LoadAvatarCatalogPresenter } from '../src/avatar/useCases/loadAvatarCatalog/loadAvatarCatalogPresenter.ts'

const catalog = {
  version: '1',
  defaultAvatarId: 'summer',
  avatars: [
    {
      id: 'summer',
      label: 'Fox',
      assetUrl: '/static/users/avatars/summer.svg?v=1',
    },
  ],
  fallback: {
    label: 'Default',
    assetUrl: '/static/users/avatars/fallback.svg?v=1',
  },
}
const signal = () => new AbortController().signal
const recorder = () => {
  const outputs = []
  return { outputs, boundary: { present: (output) => outputs.push(output) } }
}
const avatarInput = (overrides = {}) => ({
  username: 'ada',
  avatarId: 'spring',
  signal: signal(),
  ...overrides,
})

// prettier-ignore
test('loadAvatarCatalog presents the catalog and skips aborted requests', async () => {
  const ready = recorder()
  await new LoadAvatarCatalogInteractor({ async loadCatalog() { return catalog } }, ready.boundary).execute({ signal: signal() })
  assert.deepEqual(ready.outputs, [{ status: 'ready', catalog }])
  const aborted = recorder()
  const controller = new AbortController(); controller.abort()
  await new LoadAvatarCatalogInteractor({ async loadCatalog() { assert.fail('should not load an aborted catalog') } }, aborted.boundary).execute({ signal: controller.signal })
  assert.equal(aborted.outputs.length, 0)
})

// prettier-ignore
test('loadAvatarCatalog reports failures and maps output through the presenter', async () => {
  const failed = recorder()
  await new LoadAvatarCatalogInteractor({ async loadCatalog() { throw new Error('catalog unavailable') } }, failed.boundary).execute({ signal: signal() })
  assert.deepEqual(failed.outputs, [{ status: 'error', message: 'catalog unavailable' }])
  const views = []
  const presenter = new LoadAvatarCatalogPresenter((view) => views.push(view))
  presenter.present({ status: 'ready', catalog })
  presenter.present({ status: 'error', message: 'catalog unavailable' })
  assert.deepEqual(views.map((view) => view.status), ['ready', 'error'])
  assert.equal(views[0].defaultAvatarId, 'summer')
  assert.equal(views[0].byId.summer.assetUrl, catalog.avatars[0].assetUrl)
  assert.equal(views[0].fallback.assetUrl, catalog.fallback.assetUrl)
  assert.deepEqual([views[1].message, views[1].avatars], ['catalog unavailable', []])
})

// prettier-ignore
test('updateAvatar presents the server-confirmed avatar', async () => {
  const { outputs, boundary } = recorder()
  const calls = []
  const controller = new AbortController()
  await new UpdateAvatarInteractor({ async updateAvatar(username, avatarId, requestSignal) { calls.push({ username, avatarId, signal: requestSignal }); return { avatar: 'spring' } } }, boundary).execute(avatarInput({ signal: controller.signal }))
  assert.deepEqual(calls, [{ username: 'ada', avatarId: 'spring', signal: controller.signal }])
  assert.deepEqual(outputs, [{ status: 'ready', avatar: 'spring' }])
})

// prettier-ignore
test('updateAvatar maps semantic and unknown failures, rejects empty choices, and skips aborts', async () => {
  for (const [error, expected] of [[new AvatarUpdateError('Your session expired.', 'unauthorized'), { status: 'error', reason: 'unauthorized', message: 'Your session expired.' }], ['boom', { status: 'error', reason: 'failed', message: 'Could not save your avatar.' }]]) {
    const { outputs, boundary } = recorder()
    await new UpdateAvatarInteractor({ async updateAvatar() { throw error } }, boundary).execute(avatarInput())
    assert.deepEqual(outputs, [expected])
  }
  const invalid = recorder()
  let calls = 0
  await new UpdateAvatarInteractor({ async updateAvatar() { calls += 1; return { avatar: 'spring' } } }, invalid.boundary).execute(avatarInput({ avatarId: '' }))
  assert.deepEqual([calls, invalid.outputs[0].status, invalid.outputs[0].reason], [0, 'error', 'invalid'])
  const aborted = recorder()
  const controller = new AbortController(); controller.abort()
  await new UpdateAvatarInteractor({ async updateAvatar() { assert.fail('should not update an aborted avatar') } }, aborted.boundary).execute(avatarInput({ signal: controller.signal }))
  assert.equal(aborted.outputs.length, 0)
})

// prettier-ignore
test('update presenter maps semantic output to display state', () => {
  const views = []
  const presenter = new UpdateAvatarPresenter((view) => views.push(view))
  presenter.present({ status: 'ready', avatar: 'spring' })
  presenter.present({ status: 'error', reason: 'forbidden', message: 'Nope.' })
  assert.deepEqual(views, [{ status: 'ready', avatarId: 'spring', reason: null, message: '' }, { status: 'error', avatarId: null, reason: 'forbidden', message: 'Nope.' }])
})
