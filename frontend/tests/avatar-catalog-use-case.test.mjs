import assert from 'node:assert/strict'
import test from 'node:test'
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

test('loadAvatarCatalog presents the loaded catalog', async () => {
  const { outputs, boundary } = recorder()
  const interactor = new LoadAvatarCatalogInteractor(
    {
      async loadCatalog() {
        return catalog
      },
    },
    boundary,
  )

  await interactor.execute({ signal: new AbortController().signal })

  assert.deepEqual(outputs, [{ status: 'ready', catalog }])
})

test('loadAvatarCatalog reports failures and skips aborted requests', async () => {
  const { outputs, boundary } = recorder()
  const interactor = new LoadAvatarCatalogInteractor(
    {
      async loadCatalog() {
        throw new Error('catalog unavailable')
      },
    },
    boundary,
  )
  await interactor.execute({ signal: new AbortController().signal })
  assert.deepEqual(outputs, [
    { status: 'error', message: 'catalog unavailable' },
  ])

  const aborted = recorder()
  const controller = new AbortController()
  controller.abort()
  const abortedInteractor = new LoadAvatarCatalogInteractor(
    {
      async loadCatalog() {
        assert.fail('should not load an aborted catalog')
      },
    },
    aborted.boundary,
  )
  await abortedInteractor.execute({ signal: controller.signal })
  assert.equal(aborted.outputs.length, 0)
})

test('the presenter maps catalog output to display-ready view models', () => {
  const viewModels = []
  const presenter = new LoadAvatarCatalogPresenter((viewModel) =>
    viewModels.push(viewModel),
  )

  presenter.present({ status: 'ready', catalog })
  presenter.present({ status: 'error', message: 'catalog unavailable' })

  assert.equal(viewModels[0].status, 'ready')
  assert.equal(viewModels[0].defaultAvatarId, 'summer')
  assert.equal(viewModels[0].byId.summer.assetUrl, catalog.avatars[0].assetUrl)
  assert.equal(viewModels[0].fallback.assetUrl, catalog.fallback.assetUrl)
  assert.equal(viewModels[1].status, 'error')
  assert.equal(viewModels[1].message, 'catalog unavailable')
  assert.deepEqual(viewModels[1].avatars, [])
})
