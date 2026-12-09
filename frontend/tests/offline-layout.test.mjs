import assert from 'node:assert/strict'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { build } from 'vite'
import react from '@vitejs/plugin-react'
import {
  resolveLeaderboardAvatars,
  toLeaderboardViewModel,
} from '../src/home/viewModels/homeViewModel.ts'
import { toAvatarCatalogViewModel } from '../src/viewModels/avatarViewModel.ts'

const appPath = fileURLToPath(new URL('../src/app.tsx', import.meta.url))

// Bundle once in memory and share React with the server renderer.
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
        if (id === appPath) {
          return {
            code: [
              code,
              "export { default as Header } from './components/header';",
              "export { default as LeaderboardCard } from './home/components/leaderboardCard';",
            ].join('\n'),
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
    lib: { entry: appPath, formats: ['es'] },
  },
})
const output = (Array.isArray(bundle) ? bundle : [bundle])
  .flatMap((result) => result.output)
  .find((item) => item.type === 'chunk' && item.isEntry)
const {
  default: App,
  Header,
  LeaderboardCard,
} = await import(
  `data:text/javascript;base64,${Buffer.from(output.code).toString('base64')}`
)

function renderPage(pathname) {
  const originalWindow = Object.getOwnPropertyDescriptor(globalThis, 'window')
  Object.defineProperty(globalThis, 'window', {
    configurable: true,
    value: {
      location: { pathname },
      sessionStorage: { getItem: () => null },
    },
  })
  try {
    return renderToStaticMarkup(createElement(App))
  } finally {
    if (originalWindow) {
      Object.defineProperty(globalThis, 'window', originalWindow)
    } else {
      delete globalThis.window
    }
  }
}

function findNodes(node, predicate) {
  if (Array.isArray(node))
    return node.flatMap((child) => findNodes(child, predicate))
  if (!node || typeof node !== 'object') return []
  return [
    ...(predicate(node) ? [node] : []),
    ...findNodes(node.props?.children, predicate),
  ]
}

test('home renders its calendar with playable days disabled until data arrives', () => {
  const html = renderPage('/')
  assert.match(html, /Daily recording/)
  for (const day of ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']) {
    assert.ok(html.includes(day), `${day} is visible`)
  }
  const buttons = html.match(/<button\b[^>]*>/g) ?? []
  const isMonthNav = (button) =>
    /aria-label="(Previous|Next) month"/.test(button)
  const dayCells = buttons.filter((button) => !isMonthNav(button))
  assert.ok(dayCells.length >= 28)
  assert.ok(dayCells.every((button) => button.includes('disabled')))
  assert.equal(buttons.filter(isMonthNav).length, 2)
})

test('catalog and leaderboard render their own shells before backend data arrives', () => {
  for (const [path, heading, loading] of [
    ['/challenges', 'All Challenges', /Loading challenges/],
    ['/leaderboard', 'Leaderboard', /Loading leaderboard/],
  ]) {
    const html = renderPage(path)
    assert.match(html, new RegExp(`<h1[^>]*>${heading}</h1>`), path)
    assert.match(
      html,
      new RegExp(`href="${path}"[^>]*aria-current="page"`),
      path,
    )
    assert.match(html, loading, path)
    assert.doesNotMatch(html, /Daily recording|View Full Leaderboard/, path)
  }
})

test('account routes keep forms visible while the session is unknown', () => {
  for (const path of ['/login', '/signup', '/profile']) {
    const html = renderPage(path)
    assert.match(html, /name="username"/, path)
    assert.match(html, /name="password"/, path)
    if (path === '/signup') {
      assert.match(html, /name="confirmation"/)
      assert.match(html, /<select[^>]*name="group_id"/)
    } else {
      assert.doesNotMatch(html, /name="group_id"/)
    }
  }
})

test('direct challenge and results visits render without summaries or stored results', () => {
  for (const [path, message] of [
    ['/challenges/charged-twice', /Checking your account before starting/],
    ['/challenges/charged-twice/complete', /Loading your result/],
  ]) {
    assert.match(renderPage(path), message, path)
  }
})

test('navbar links use callbacks for normal clicks and preserve native modified clicks', () => {
  for (const page of ['challenges', 'leaderboard']) {
    const actions = []
    const tree = Header({
      onChallenges: () => actions.push('challenges'),
      onLeaderboard: () => actions.push('leaderboard'),
      activePage: page,
    })
    const [link] = findNodes(
      tree,
      (node) => node.type === 'a' && node.props.href === `/${page}`,
    )
    assert.ok(link, page)
    assert.equal(link.props['aria-current'], 'page')
    const click = {
      button: 0,
      preventDefault: () => actions.push('prevent-default'),
    }
    link.props.onClick(click)
    assert.deepEqual(actions, ['prevent-default', page])
    for (const modifiers of [
      { ctrlKey: true },
      { metaKey: true },
      { shiftKey: true },
      { altKey: true },
      { button: 1 },
      { defaultPrevented: true },
    ]) {
      link.props.onClick({ ...click, ...modifiers })
    }
    assert.deepEqual(actions, ['prevent-default', page])
  }
})

test('leaderboard renders rankings, empty results, and a working retry action', () => {
  const catalog = toAvatarCatalogViewModel({
    version: '1',
    defaultAvatarId: 'spring',
    avatars: [
      { id: 'spring', label: 'Spring', assetUrl: '/avatars/spring.svg' },
    ],
    fallback: { label: 'Default', assetUrl: '/avatars/default.svg' },
  })
  const props = {
    variant: 'page',
    viewModel: resolveLeaderboardAvatars(
      toLeaderboardViewModel(
        [
          {
            userId: 1,
            username: 'Top learner',
            avatar: 'spring',
            totalScore: 12,
          },
          { userId: 2, username: 'Current learner', avatar: '', totalScore: 9 },
        ],
        2,
      ),
      catalog,
    ),
  }
  const ready = renderToStaticMarkup(createElement(LeaderboardCard, props))
  assert.match(ready, /Top learner/)
  assert.match(ready, /Current learner/)
  assert.ok(ready.indexOf('Top learner') < ready.indexOf('Current learner'))
  assert.match(ready, /12pts/)
  assert.match(ready, /9pts/)
  assert.match(ready, /\(you\)/)
  for (const variant of ['card', 'page']) {
    const html = renderToStaticMarkup(
      createElement(LeaderboardCard, { ...props, variant }),
    )
    assert.match(
      html,
      /<img[^>]*src="\/avatars\/spring\.svg"[^>]*alt=""[^>]*>[^<]*<span[^>]*>Top learner/,
    )
    assert.match(
      html,
      /<img[^>]*src="\/avatars\/default\.svg"[^>]*>[^<]*<span[^>]*>Current learner/,
    )
  }
  const empty = renderToStaticMarkup(
    createElement(LeaderboardCard, {
      ...props,
      viewModel: { ...props.viewModel, entries: [] },
    }),
  )
  assert.match(empty, /No rankings yet/)
  let retried = false
  const failedProps = {
    ...props,
    viewModel: {
      status: 'error',
      entries: [],
      message: 'Leaderboard unavailable',
    },
    onRetry: () => {
      retried = true
    },
  }
  const failed = renderToStaticMarkup(
    createElement(LeaderboardCard, failedProps),
  )
  assert.match(failed, /Leaderboard unavailable/)
  assert.match(failed, /Retry leaderboard/)
  const [retry] = findNodes(
    LeaderboardCard(failedProps),
    (node) => node.type === 'button',
  )
  assert.ok(retry)
  retry.props.onClick()
  assert.equal(retried, true)
})
