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

test('search sends combined filters to the backend with URL encoding', async (t) => {
  const signal = new AbortController().signal
  t.mock.method(globalThis, 'fetch', async (url, options) => {
    const parsed = new URL(url, 'http://localhost')
    assert.equal(parsed.pathname, '/api/challenges/')
    assert.deepEqual(Object.fromEntries(parsed.searchParams), {
      name: 'Password & login?',
      category: 'account',
      date: '2026-10-15',
      difficulty: '2',
    })
    assert.equal(options.signal, signal)
    assert.equal(options.credentials, 'same-origin')
    assert.equal(options.cache, 'no-store')
    return Response.json({ challenges: [challenge] })
  })
  assert.deepEqual(
    await challengeSearchApi.searchChallenges(
      {
        name: '  Password & login?  ',
        category: 'account',
        date: '2026-10-15',
        difficulty: '2',
      },
      signal,
    ),
    [challenge],
  )
})

test('each filter works independently and blank filters are omitted', async (t) => {
  for (const [key, value] of Object.entries({
    name: 'password',
    category: 'work',
    date: '2026-10-15',
    difficulty: '5',
  })) {
    t.mock.method(globalThis, 'fetch', async (url) => {
      assert.deepEqual(
        Object.fromEntries(new URL(url, 'http://localhost').searchParams),
        { [key]: value },
      )
      return Response.json({ challenges: [] })
    })
    await challengeSearchApi.searchChallenges(
      { ...emptyChallengeSearchFilters, [key]: value },
      new AbortController().signal,
    )
  }
})

test('cleared filters load all challenges without query parameters', async (t) => {
  t.mock.method(globalThis, 'fetch', async (url) => {
    assert.equal(url, '/api/challenges/')
    return Response.json({ challenges: [] })
  })
  assert.deepEqual(
    await challengeSearchApi.searchChallenges(
      { ...emptyChallengeSearchFilters, name: '   ' },
      new AbortController().signal,
    ),
    [],
  )
})

test('search surfaces backend validation and connection errors', async (t) => {
  for (const [response, message] of [
    [
      Response.json({ detail: 'Invalid category filter.' }, { status: 400 }),
      /Invalid category filter/,
    ],
    [new Response('<html>Error</html>', { status: 500 }), /Django backend/],
  ]) {
    t.mock.method(globalThis, 'fetch', async () => response)
    await assert.rejects(
      challengeSearchApi.searchChallenges(
        emptyChallengeSearchFilters,
        new AbortController().signal,
      ),
      message,
    )
  }
})

test('search rejects malformed summaries before presenting results', async (t) => {
  for (const payload of [
    null,
    {},
    { challenges: null },
    { challenges: [{}] },
    { challenges: [{ ...challenge, difficulty: 6 }] },
    { challenges: [{ ...challenge, challenge_date: 'invalid' }] },
  ]) {
    t.mock.method(globalThis, 'fetch', async () => Response.json(payload))
    await assert.rejects(
      challengeSearchApi.searchChallenges(
        emptyChallengeSearchFilters,
        new AbortController().signal,
      ),
      /unexpected format/,
    )
  }
})

test('search use case forwards filters and preserves backend relevance order', async () => {
  const outputs = []
  const signal = new AbortController().signal
  const filters = { ...emptyChallengeSearchFilters, name: 'passwrd' }
  const challenges = [challenge, { ...challenge, slug: 'another-password' }]
  const interactor = new SearchChallengesInteractor(
    {
      async searchChallenges(actualFilters, actualSignal) {
        assert.deepEqual(actualFilters, filters)
        assert.equal(actualSignal, signal)
        return challenges
      },
    },
    { present: (output) => outputs.push(output) },
  )
  await interactor.execute({ filters, signal })
  assert.deepEqual(outputs, [
    { status: 'loading' },
    { status: 'ready', challenges },
  ])
})

test('search errors can be retried and an empty result is a success', async () => {
  const outputs = []
  let attempts = 0
  const interactor = new SearchChallengesInteractor(
    {
      async searchChallenges() {
        if (attempts++ === 0) throw new Error('Search unavailable')
        return []
      },
    },
    { present: (output) => outputs.push(output) },
  )
  const input = {
    filters: emptyChallengeSearchFilters,
    signal: new AbortController().signal,
  }
  await interactor.execute(input)
  await interactor.execute(input)
  assert.deepEqual(outputs, [
    { status: 'loading' },
    { status: 'error', message: 'Search unavailable' },
    { status: 'loading' },
    { status: 'ready', challenges: [] },
  ])
})

test('clearing filters keeps cards visible until the refreshed results arrive', async () => {
  const views = []
  let resolveRefresh
  const refresh = new Promise((resolve) => {
    resolveRefresh = resolve
  })
  const interactor = new SearchChallengesInteractor(
    {
      async searchChallenges(filters) {
        return filters.name ? [challenge] : refresh
      },
    },
    new SearchChallengesPresenter((view) => views.push(view)),
  )
  const signal = new AbortController().signal
  await interactor.execute({
    filters: { ...emptyChallengeSearchFilters, name: 'pass' },
    signal,
  })
  const previousCards = views.at(-1).challenges
  const clearing = interactor.execute({
    filters: emptyChallengeSearchFilters,
    signal,
  })
  assert.equal(views.at(-1).status, 'loading')
  assert.equal(views.at(-1).challenges, previousCards)
  resolveRefresh([
    challenge,
    { ...challenge, slug: 'charged-twice', name: 'Charged Twice' },
  ])
  await clearing
  assert.equal(views.at(-1).status, 'ready')
  assert.deepEqual(
    views.at(-1).challenges.map((item) => item.slug),
    ['forgot-password-x3', 'charged-twice'],
  )
})

test('already cancelled searches never call the gateway or presenter', async () => {
  const controller = new AbortController()
  controller.abort()
  await new SearchChallengesInteractor(
    { searchChallenges: () => assert.fail('gateway called') },
    { present: () => assert.fail('presenter called') },
  ).execute({ filters: emptyChallengeSearchFilters, signal: controller.signal })
})

test('superseded searches cannot overwrite newer results or report errors', async () => {
  for (const fail of [false, true]) {
    const controller = new AbortController()
    const outputs = []
    let resolveOld
    let rejectOld
    const pending = new Promise((resolve, reject) => {
      resolveOld = resolve
      rejectOld = reject
    })
    const interactor = new SearchChallengesInteractor(
      {
        async searchChallenges(filters) {
          return filters.name === 'old' ? pending : [challenge]
        },
      },
      { present: (output) => outputs.push(output) },
    )
    const old = interactor.execute({
      filters: { ...emptyChallengeSearchFilters, name: 'old' },
      signal: controller.signal,
    })
    controller.abort()
    await interactor.execute({
      filters: emptyChallengeSearchFilters,
      signal: new AbortController().signal,
    })
    if (fail) rejectOld(new Error('Old request failed'))
    else resolveOld([])
    await old
    assert.deepEqual(outputs, [
      { status: 'loading' },
      { status: 'loading' },
      { status: 'ready', challenges: [challenge] },
    ])
  }
})

test('search presenter supplies display labels, result counts, and empty states', () => {
  const views = []
  const presenter = new SearchChallengesPresenter((view) => views.push(view))
  presenter.present({ status: 'ready', challenges: [challenge] })
  assert.equal(views[0].message, '1 challenge found')
  assert.deepEqual(views[0].challenges[0], {
    slug: challenge.slug,
    name: challenge.name,
    dateLabel: 'Thursday, October 15, 2026',
    categoryLabel: 'Account Help',
    difficultyLabel: 'Difficulty 2 of 5',
  })
  presenter.present({ status: 'ready', challenges: [challenge, challenge] })
  assert.equal(views[1].message, '2 challenges found')
  presenter.present({ status: 'loading' })
  assert.equal(views[2].status, 'loading')
  assert.equal(views[2].message, 'Updating challenges…')
  assert.equal(views[2].challenges, views[1].challenges)
  presenter.present({ status: 'ready', challenges: [] })
  assert.match(views[3].message, /No challenges found/)
  presenter.present({ status: 'error', message: 'Unavailable' })
  assert.equal(views[4].status, 'error')
  assert.equal(views[4].message, 'Unavailable')
})
