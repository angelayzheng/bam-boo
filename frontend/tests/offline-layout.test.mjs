import assert from 'node:assert/strict'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { build } from 'vite'
import react from '@vitejs/plugin-react'

// Bundle JSX in memory with the existing build tools; share React with the renderer.
const bundle = await build({
  configFile: false,
  logLevel: 'silent',
  plugins: [
    {
      name: 'external-test-react',
      enforce: 'pre',
      resolveId(id) {
        if (id === 'react' || id.startsWith('react/')) {
          return { id: import.meta.resolve(id), external: true }
        }
      },
      transform(code, id) {
        if (id === fileURLToPath(new URL('../src/app.tsx', import.meta.url))) {
          return {
            code: `${code}\nexport { default as ResultsPage } from './pages/resultsPage';\nexport { default as ChallengeBrowser } from './challengeCatalog/components/challengeBrowser';\nexport { default as ChallengesPage } from './pages/challengesPage';\nexport { default as Header } from './components/header';\nexport { default as AccountDetails } from './profile/components/accountDetails';\nexport { default as AvatarPicker } from './profile/components/avatarPicker';\nexport { default as ToneStage } from './challenge/components/toneStage';`,
            map: null,
          }
        }
      },
    },
    react(),
  ],
  build: {
    write: false,
    minify: false,
    lib: {
      entry: fileURLToPath(new URL('../src/app.tsx', import.meta.url)),
      formats: ['es'],
    },
  },
})
const output = (Array.isArray(bundle) ? bundle : [bundle])
  .flatMap((result) => result.output)
  .find((item) => item.type === 'chunk' && item.isEntry)
const {
  default: App,
  ResultsPage,
  ChallengeBrowser,
  ChallengesPage,
  Header,
  AccountDetails,
  AvatarPicker,
  ToneStage,
} = await import(
  `data:text/javascript;base64,${Buffer.from(output.code).toString('base64')}`
)

function renderPage(t, pathname) {
  const originalWindow = globalThis.window
  globalThis.window = {
    location: { pathname },
    sessionStorage: { getItem: () => null },
  }
  t.after(() => {
    globalThis.window = originalWindow
  })
  return renderToStaticMarkup(createElement(App))
}

test('home renders its calendar immediately without backend data', (t) => {
  const html = renderPage(t, '/')
  for (const day of ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']) {
    assert.ok(html.includes(day))
  }
  assert.match(html, /Daily recording/)
  assert.match(html, /Connecting to recordings and account services/)
  assert.doesNotMatch(html, /Start challenge|Begin →|Recording unavailable/)
  // Calendar actions stay disabled until a real recording is available.
  const buttons = html.match(/<button\b[^>]*>/g) ?? []
  const isMonthNav = (button) =>
    /aria-label="(Previous|Next) month"/.test(button)
  const dayCells = buttons.filter((button) => !isMonthNav(button))
  assert.ok(dayCells.length >= 28)
  assert.ok(dayCells.every((button) => button.includes('disabled')))
  // Month navigation is always available.
  assert.equal(buttons.filter(isMonthNav).length, 2)
  assert.match(html, /href="\/challenges"/)
  assert.match(html, /All Challenges/)
  assert.doesNotMatch(html, /role="search"|Loading challenges/)
})

test('all challenges renders search on direct visits before account or backend data loads', (t) => {
  for (const path of ['/challenges', '/challenges/']) {
    const html = renderPage(t, path)
    assert.match(html, /<h1[^>]*>All Challenges<\/h1>/)
    assert.match(html, /href="\/challenges"[^>]*aria-current="page"/)
    assert.doesNotMatch(html, /Daily recording|Previous month|Next month/)
    assert.match(html, /role="search"/)
    assert.match(html, /<input[^>]*type="search"[^>]*name="name"/)
    assert.match(html, /<select[^>]*name="category"/)
    assert.match(html, /<select[^>]*name="difficulty"/)
    assert.match(html, /<input[^>]*type="date"[^>]*name="date"/)
    assert.match(html, /Loading challenges/)
  }
})

test('all challenges navbar navigation uses callbacks and preserves modified clicks', () => {
  const actions = []
  const tree = Header({
    onChallenges: () => actions.push('all-challenges'),
    activePage: 'challenges',
  })
  const nodes = []
  const visit = (node) => {
    if (Array.isArray(node)) return node.forEach(visit)
    if (!node || typeof node !== 'object') return
    nodes.push(node)
    visit(node.props?.children)
  }
  visit(tree)
  const link = nodes.find(
    (node) => node.type === 'a' && node.props.href === '/challenges',
  )
  assert.equal(link.props.children, 'All Challenges')
  assert.equal(link.props['aria-current'], 'page')
  const click = {
    button: 0,
    preventDefault: () => actions.push('prevent-default'),
  }
  link.props.onClick(click)
  assert.deepEqual(actions, ['prevent-default', 'all-challenges'])
  for (const modifiers of [
    { ctrlKey: true },
    { metaKey: true },
    { shiftKey: true },
    { altKey: true },
    { button: 1 },
  ]) {
    link.props.onClick({ ...click, ...modifiers })
  }
  assert.deepEqual(actions, ['prevent-default', 'all-challenges'])
})

test('challenge browser renders combined filters, playable results, empty and retry states', () => {
  const props = {
    filters: {
      name: 'password',
      category: 'account',
      difficulty: '2',
      date: '2026-10-15',
    },
    viewModel: {
      status: 'ready',
      message: '1 challenge found',
      challenges: [
        {
          slug: 'forgot-password-x3',
          name: 'Forgot Password x3',
          categoryLabel: 'Account Help',
          difficultyLabel: 'Difficulty 2 of 5',
          dateLabel: 'Thursday, October 15, 2026',
        },
      ],
    },
    onChangeFilter() {},
    onSubmit() {},
    onClear() {},
    onRetry() {},
    onOpenChallenge() {},
  }
  const render = (viewModel = props.viewModel) =>
    renderToStaticMarkup(
      createElement(ChallengeBrowser, { ...props, viewModel }),
    )
  const ready = render()
  assert.match(ready, /value="password"/)
  assert.match(ready, /value="account" selected=""/)
  assert.match(ready, /value="2" selected=""/)
  assert.match(ready, /value="2026-10-15"/)
  assert.match(ready, /1 challenge found/)
  assert.match(ready, /Difficulty 2 of 5/)
  assert.match(ready, /aria-label="Play Forgot Password x3"/)
  assert.match(ready, /Clear filters/)
  assert.doesNotMatch(ready, /Retry search/)
  const refreshing = render({
    ...props.viewModel,
    status: 'loading',
    message: 'Updating challenges…',
  })
  assert.match(refreshing, /aria-busy="true"/)
  assert.match(refreshing, /Play Forgot Password x3/)
  const empty = render({
    status: 'ready',
    message: 'No challenges found.',
    challenges: [],
  })
  assert.match(empty, /No challenges found/)
  assert.doesNotMatch(empty, /Play challenge/)
  const failed = render({
    status: 'error',
    message: 'Backend unavailable',
    challenges: [],
  })
  assert.match(failed, /Backend unavailable/)
  assert.match(failed, /Retry search/)
  assert.doesNotMatch(failed, /Play challenge/)
})

test('challenge browser forwards form actions and opens the selected result slug', () => {
  const actions = []
  const tree = ChallengeBrowser({
    filters: { name: '', category: '', date: '', difficulty: '' },
    viewModel: {
      status: 'ready',
      message: '1 challenge found',
      challenges: [{ slug: 'selected-challenge', name: 'Selected challenge' }],
    },
    onChangeFilter: (key, value) => actions.push([key, value]),
    onSubmit: () => actions.push('submit'),
    onClear: () => actions.push('clear'),
    onOpenChallenge: (slug) => actions.push(['open', slug]),
    onRetry() {},
  })
  const nodes = []
  const visit = (node) => {
    if (Array.isArray(node)) return node.forEach(visit)
    if (!node || typeof node !== 'object') return
    nodes.push(node)
    visit(node.props?.children)
  }
  visit(tree)
  for (const [key, value] of Object.entries({
    name: 'password',
    category: 'account',
    difficulty: '2',
    date: '2026-10-15',
  })) {
    nodes
      .find((node) => node.props?.name === key)
      .props.onChange({ target: { value } })
  }
  nodes
    .find((node) => node.type === 'form')
    .props.onSubmit({
      preventDefault: () => actions.push('prevent-default'),
    })
  nodes
    .find(
      (node) => node.props?.onClick && node.props.children === 'Clear filters',
    )
    .props.onClick()
  nodes
    .find((node) => node.props?.['aria-label'] === 'Play Selected challenge')
    .props.onClick()
  assert.deepEqual(actions, [
    ['name', 'password'],
    ['category', 'account'],
    ['difficulty', '2'],
    ['date', '2026-10-15'],
    'prevent-default',
    'submit',
    'clear',
    ['open', 'selected-challenge'],
  ])
})

test('signed-in headers render catalog avatars in compact and full layouts', () => {
  const user = {
    id: 7,
    username: 'ada',
    email: 'ada@example.com',
    avatar: 'summer',
  }
  const avatar = {
    id: 'summer',
    label: 'Fox',
    assetUrl: '/static/users/avatars/summer.svg?v=1',
  }

  const full = renderToStaticMarkup(
    createElement(Header, { user, avatar, onHome() {}, onAccount() {} }),
  )
  assert.match(full, /src="\/static\/users\/avatars\/summer\.svg\?v=1"/)
  assert.match(full, /ada/)
  assert.doesNotMatch(full, />AD</)

  const compact = renderToStaticMarkup(
    createElement(Header, {
      compact: true,
      user,
      avatar,
      onHome() {},
      onAccount() {},
    }),
  )
  assert.match(compact, /aria-label="ada profile"/)
  assert.match(compact, /src="\/static\/users\/avatars\/summer\.svg\?v=1"/)

  const guest = renderToStaticMarkup(
    createElement(Header, { compact: true, user: null, onHome() {} }),
  )
  assert.doesNotMatch(guest, /<img[^>]+users\/avatars/)
})

test('all challenges shows the signed-in catalog avatar alongside its navigation', () => {
  const avatar = {
    id: 'winter',
    label: 'Winter Leaf',
    assetUrl: '/static/users/avatars/winter.svg?v=1',
  }
  const html = renderToStaticMarkup(
    createElement(ChallengesPage, {
      user: {
        id: 7,
        username: 'ada',
        email: 'ada@example.com',
        avatar: 'winter',
      },
      accountLoading: false,
      avatarCatalog: {
        status: 'ready',
        version: '1',
        defaultAvatarId: 'summer',
        avatars: [avatar],
        byId: { winter: avatar },
        fallback: { id: null, label: 'Default', assetUrl: null },
        message: '',
      },
      onAccount() {},
      onHome() {},
      onChallenges() {},
      onOpenChallenge() {},
    }),
  )
  assert.match(html, /src="\/static\/users\/avatars\/winter\.svg\?v=1"/)
  assert.match(html, /href="\/challenges"[^>]*aria-current="page"/)
  assert.match(html, /role="search"/)
  assert.match(html, /All Challenges/)
})

test('account details render the catalog avatar instead of an emoji', () => {
  const html = renderToStaticMarkup(
    createElement(AccountDetails, {
      username: 'ada',
      email: 'ada@example.com',
      avatar: {
        id: 'spring',
        label: 'Owl',
        assetUrl: '/static/users/avatars/owl.svg?v=1',
      },
    }),
  )
  assert.match(html, /src="\/static\/users\/avatars\/owl\.svg\?v=1"/)
  assert.match(html, /alt="Owl avatar"/)
  assert.doesNotMatch(html, /bg-green-pale/)
})

test('the avatar picker renders selectable, selected, and retryable states', () => {
  const summer = {
    id: 'summer',
    label: 'Fox',
    assetUrl: '/static/users/avatars/summer.svg?v=1',
  }
  const owl = {
    id: 'spring',
    label: 'Owl',
    assetUrl: '/static/users/avatars/owl.svg?v=1',
  }

  const ready = renderToStaticMarkup(
    createElement(AvatarPicker, {
      viewModel: {
        status: 'idle',
        selectedAvatarId: 'summer',
        options: [summer, owl],
        message: '',
        canRetryCatalog: false,
      },
      onSelect() {},
    }),
  )
  assert.match(ready, /aria-pressed="true"/)
  assert.match(ready, /aria-pressed="false"/)
  assert.match(ready, />Fox</)
  assert.match(ready, />Owl</)

  const retry = renderToStaticMarkup(
    createElement(AvatarPicker, {
      viewModel: {
        status: 'error',
        selectedAvatarId: 'summer',
        options: [],
        message: 'Catalog unavailable.',
        canRetryCatalog: true,
      },
      onSelect() {},
      onRetryCatalog() {},
    }),
  )
  assert.match(retry, /Catalog unavailable/)
  assert.match(retry, /Retry avatars/)
})

test('login and signup forms remain visible while the session request is pending', (t) => {
  const login = renderPage(t, '/login')
  assert.match(login, /Welcome back/)
  assert.match(login, /name="username"/)
  assert.match(login, /name="password"/)
  assert.doesNotMatch(login, /name="group_id"/)
  assert.match(login, /Checking account…/)
  const signup = renderPage(t, '/signup')
  assert.match(signup, /Create an account/)
  assert.match(signup, /name="email"/)
  assert.match(signup, /name="confirmation"/)
  assert.match(signup, /<select[^>]*name="group_id"/)
})

test('a direct profile visit shows the login form while the account is unknown', (t) => {
  const html = renderPage(t, '/profile')
  assert.match(html, /name="username"/)
  assert.doesNotMatch(html, /Account unavailable/)
})

test('a direct slug URL starts the challenge before summaries load', (t) => {
  const html = renderPage(t, '/challenges/charged-twice')
  assert.match(html, /Checking your account before starting the challenge/)
})

test('the tone stage shows retry feedback only after an incorrect tone', () => {
  const props = {
    opening: {
      key: '/media/c1.txt',
      type: 'question',
      text: 'Customer opening',
      transcriptUrl: '/media/c1.txt',
      audioUrl: '/media/c1.mp3',
    },
    tone: 'calm',
    tonePending: false,
    toneError: '',
    onToneChange() {},
    onSubmit() {},
  }
  const render = (overrides) =>
    renderToStaticMarkup(createElement(ToneStage, { ...props, ...overrides }))
  assert.match(render({ toneCorrect: false }), /Not quite/)
  assert.doesNotMatch(render({ toneCorrect: null }), /Not quite/)
  assert.doesNotMatch(render({ toneCorrect: true }), /Not quite/)
  assert.doesNotMatch(
    render({ toneCorrect: false, toneError: 'Tone scoring is unavailable.' }),
    /Not quite/,
  )
})

test('a direct results URL renders the results shell before storage loads', (t) => {
  const html = renderPage(t, '/challenges/charged-twice/complete')
  assert.match(html, /Loading your result/)
})

test('results distinguish saving, saved, retryable failure, guests, and another account', () => {
  const claim = (overrides = {}) => ({
    status: 'saving',
    message: 'Saving your score…',
    showLogin: false,
    showProfile: false,
    canRetry: false,
    ...overrides,
  })
  const props = {
    viewModel: {
      status: 'ready',
      challengeName: 'Test recording',
      dateLabel: 'Thursday, October 15, 2026',
      heading: 'Beautifully handled.',
      starCount: 3,
      stars: [true, true, true],
      achievements: [
        { earned: true, title: 'Read the tone', detail: 'Tone matched.' },
        { earned: true, title: 'Quick instinct', detail: 'Fast.' },
        { earned: true, title: 'Correct next step', detail: 'Reset.' },
      ],
    },
    claimViewModel: claim(),
    onHome() {},
    onRetry() {},
    onRetryClaim() {},
    onLogin() {},
    onProfile() {},
  }
  const render = (extra) =>
    renderToStaticMarkup(createElement(ResultsPage, { ...props, ...extra }))
  assert.match(render(), /Saving your score/)
  assert.match(
    render({
      claimViewModel: claim({
        status: 'saved',
        message: 'Score saved to your profile. Your best score counts.',
        showProfile: true,
      }),
    }),
    /Score saved to your profile/,
  )
  const failed = render({
    claimViewModel: claim({
      status: 'error',
      message: 'Could not save your score. Backend unavailable.',
      canRetry: true,
    }),
  })
  assert.match(failed, /Retry saving/)
  assert.doesNotMatch(failed, /Score saved to your profile/)
  assert.match(
    render({
      claimViewModel: claim({
        status: 'guest',
        message: 'Your result is kept in this browser session.',
        showLogin: true,
      }),
    }),
    /Log in to save your score/,
  )
  assert.match(
    render({
      claimViewModel: claim({
        status: 'other-account',
        message:
          'This result belongs to another session. Retry the challenge to save a score to this account.',
      }),
    }),
    /another session/,
  )
})

test('results render loading and unavailable states', () => {
  const props = {
    viewModel: { status: 'loading', message: 'Loading your result…' },
    claimViewModel: {
      status: 'checking',
      message: 'Checking your account before saving…',
      showLogin: false,
      showProfile: false,
      canRetry: false,
    },
    onHome() {},
    onRetry() {},
    onRetryClaim() {},
    onLogin() {},
    onProfile() {},
  }
  const loading = renderToStaticMarkup(createElement(ResultsPage, { ...props }))
  assert.match(loading, /Loading your result/)
  const unavailable = renderToStaticMarkup(
    createElement(ResultsPage, {
      ...props,
      viewModel: {
        status: 'unavailable',
        message: 'This result is no longer available.',
      },
    }),
  )
  assert.match(unavailable, /no longer available/)
  assert.match(unavailable, /Back to calendar/)
})
