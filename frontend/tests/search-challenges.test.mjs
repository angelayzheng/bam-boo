import assert from 'node:assert/strict'
import test from 'node:test'
import { challengeSearchApi } from '../src/challengeCatalog/dataAccessInterface/challengeSearchGatewayApi.ts'
import { SearchChallengesInteractor } from '../src/challengeCatalog/useCases/searchChallenges/searchChallengesInteractor.ts'
import { SearchChallengesPresenter } from '../src/challengeCatalog/useCases/searchChallenges/searchChallengesPresenter.ts'
import { emptyChallengeSearchFilters } from '../src/challengeCatalog/viewModels/challengeSearchViewModel.ts'

const challenge = {
  name: 'Forgot Password x3',
  slug: 'forgot-password-x3',
  challenge_date: '2026-10-15',
  difficulty: 2,
  category: 'account',
}
const signal = () => new AbortController().signal
const params = (url) =>
  Object.fromEntries(new URL(url, 'http://localhost').searchParams)
const mockFetch = (t, handler) => t.mock.method(globalThis, 'fetch', handler)

// prettier-ignore
test('search sends combined filters with URL encoding and omits blank filters', async (t) => {
  const controller = new AbortController()
  mockFetch(t, async (url, options) => {
    assert.equal(new URL(url, 'http://localhost').pathname, '/api/challenges/')
    assert.deepEqual(params(url), { name: 'Password & login?', category: 'account', date: '2026-10-15', difficulty: '2' })
    assert.deepEqual([options.signal, options.credentials, options.cache], [controller.signal, 'same-origin', 'no-store'])
    return Response.json({ challenges: [challenge] })
  })
  assert.deepEqual(await challengeSearchApi.searchChallenges({ name: '  Password & login?  ', category: 'account', date: '2026-10-15', difficulty: '2' }, controller.signal), [challenge])
  for (const [key, value] of Object.entries({ name: 'password', category: 'work', date: '2026-10-15', difficulty: '5' })) {
    const mock = mockFetch(t, async (url) => { assert.deepEqual(params(url), { [key]: value }); return Response.json({ challenges: [] }) })
    await challengeSearchApi.searchChallenges({ ...emptyChallengeSearchFilters, [key]: value }, signal())
    mock.mock.restore()
  }
  mockFetch(t, async (url) => { assert.equal(url, '/api/challenges/'); return Response.json({ challenges: [] }) })
  assert.deepEqual(await challengeSearchApi.searchChallenges({ ...emptyChallengeSearchFilters, name: '   ' }, signal()), [])
})

// prettier-ignore
test('search surfaces backend, connection, and malformed payload failures', async (t) => {
  for (const [response, message] of [[Response.json({ detail: 'Invalid category filter.' }, { status: 400 }), /Invalid category filter/], [new Response('<html>Error</html>', { status: 500 }), /Django backend/]]) {
    const mock = mockFetch(t, async () => response)
    await assert.rejects(challengeSearchApi.searchChallenges(emptyChallengeSearchFilters, signal()), message)
    mock.mock.restore()
  }
  for (const payload of [null, {}, { challenges: null }, { challenges: [{}] }, { challenges: [{ ...challenge, difficulty: 6 }] }, { challenges: [{ ...challenge, challenge_date: 'invalid' }] }]) {
    const mock = mockFetch(t, async () => Response.json(payload))
    await assert.rejects(challengeSearchApi.searchChallenges(emptyChallengeSearchFilters, signal()), /unexpected format/)
    mock.mock.restore()
  }
})

// prettier-ignore
test('search use case forwards filters, preserves order, and retries after errors', async () => {
  const outputs = []
  const controller = new AbortController()
  const filters = { ...emptyChallengeSearchFilters, name: 'passwrd' }
  const challenges = [challenge, { ...challenge, slug: 'another-password' }]
  const interactor = new SearchChallengesInteractor({ async searchChallenges(actualFilters, actualSignal) { assert.deepEqual(actualFilters, filters); assert.equal(actualSignal, controller.signal); return challenges } }, { present: (output) => outputs.push(output) })
  await interactor.execute({ filters, signal: controller.signal })
  assert.deepEqual(outputs, [{ status: 'loading' }, { status: 'ready', challenges }])
  const retryOutputs = []
  let attempts = 0
  const retry = new SearchChallengesInteractor({ async searchChallenges() { if (attempts++ === 0) throw new Error('Search unavailable'); return [] } }, { present: (output) => retryOutputs.push(output) })
  const input = { filters: emptyChallengeSearchFilters, signal: signal() }
  await retry.execute(input)
  await retry.execute(input)
  assert.deepEqual(retryOutputs, [{ status: 'loading' }, { status: 'error', message: 'Search unavailable' }, { status: 'loading' }, { status: 'ready', challenges: [] }])
})

// prettier-ignore
test('clearing filters keeps previous cards visible until refreshed results arrive', async () => {
  const views = []
  let resolveRefresh
  const refresh = new Promise((resolve) => { resolveRefresh = resolve })
  const interactor = new SearchChallengesInteractor({ async searchChallenges(filters) { return filters.name ? [challenge] : refresh } }, new SearchChallengesPresenter((view) => views.push(view)))
  const controller = new AbortController()
  await interactor.execute({ filters: { ...emptyChallengeSearchFilters, name: 'pass' }, signal: controller.signal })
  const previousCards = views.at(-1).challenges
  const clearing = interactor.execute({ filters: emptyChallengeSearchFilters, signal: controller.signal })
  assert.deepEqual([views.at(-1).status, views.at(-1).challenges], ['loading', previousCards])
  resolveRefresh([challenge, { ...challenge, slug: 'charged-twice', name: 'Charged Twice' }])
  await clearing
  assert.deepEqual([views.at(-1).status, views.at(-1).challenges.map((item) => item.slug)], ['ready', ['forgot-password-x3', 'charged-twice']])
})

// prettier-ignore
test('pre-aborted and superseded searches never overwrite newer results', async () => {
  const controller = new AbortController(); controller.abort()
  await new SearchChallengesInteractor({ searchChallenges: () => assert.fail('gateway called') }, { present: () => assert.fail('presenter called') }).execute({ filters: emptyChallengeSearchFilters, signal: controller.signal })
  for (const fail of [false, true]) {
    const oldController = new AbortController()
    const outputs = []
    let resolveOld, rejectOld
    const pending = new Promise((resolve, reject) => { resolveOld = resolve; rejectOld = reject })
    const interactor = new SearchChallengesInteractor({ async searchChallenges(filters) { return filters.name === 'old' ? pending : [challenge] } }, { present: (output) => outputs.push(output) })
    const old = interactor.execute({ filters: { ...emptyChallengeSearchFilters, name: 'old' }, signal: oldController.signal })
    oldController.abort()
    await interactor.execute({ filters: emptyChallengeSearchFilters, signal: signal() })
    if (fail) rejectOld(new Error('Old request failed'))
    else resolveOld([])
    await old
    assert.deepEqual(outputs, [{ status: 'loading' }, { status: 'loading' }, { status: 'ready', challenges: [challenge] }])
  }
})

// prettier-ignore
test('search presenter supplies labels, counts, empty states, loading retention, and errors', () => {
  const views = []
  const presenter = new SearchChallengesPresenter((view) => views.push(view))
  presenter.present({ status: 'ready', challenges: [challenge] })
  assert.equal(views[0].message, '1 challenge found')
  assert.deepEqual(views[0].challenges[0], { slug: challenge.slug, name: challenge.name, dateLabel: 'Thursday, October 15, 2026', categoryLabel: 'Account Help', difficultyLabel: 'Difficulty 2 of 5' })
  presenter.present({ status: 'ready', challenges: [challenge, challenge] })
  assert.equal(views[1].message, '2 challenges found')
  presenter.present({ status: 'loading' })
  assert.deepEqual([views[2].status, views[2].message, views[2].challenges], ['loading', 'Updating challenges…', views[1].challenges])
  presenter.present({ status: 'ready', challenges: [] })
  assert.match(views[3].message, /No challenges found/)
  presenter.present({ status: 'error', message: 'Unavailable' })
  assert.deepEqual([views[4].status, views[4].message], ['error', 'Unavailable'])
})
