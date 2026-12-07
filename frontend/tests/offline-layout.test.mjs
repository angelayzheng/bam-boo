import assert from 'node:assert/strict'
import test from 'node:test'
import { fileURLToPath } from 'node:url'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import { build } from 'vite'
import react from '@vitejs/plugin-react'

const appPath = fileURLToPath(new URL('../src/app.tsx', import.meta.url))
const bundle = await build({
  configFile: false,
  logLevel: 'silent',
  plugins: [
    {
      name: 'external-test-react',
      enforce: 'pre',
      resolveId(id) {
        if (id === 'react' || id.startsWith('react/'))
          return { id: import.meta.resolve(id), external: true }
      },
      transform(code, id) {
        if (id === appPath)
          return {
            code: `${code}\nexport { default as Avatar } from './components/avatar';`,
            map: null,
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
const { default: App, Avatar } = await import(
  `data:text/javascript;base64,${Buffer.from(output.code).toString('base64')}`
)

function renderPage(pathname) {
  const originalWindow = Object.getOwnPropertyDescriptor(globalThis, 'window')
  Object.defineProperty(globalThis, 'window', {
    configurable: true,
    value: { location: { pathname }, sessionStorage: { getItem: () => null } },
  })
  try {
    return renderToStaticMarkup(createElement(App))
  } finally {
    if (originalWindow)
      Object.defineProperty(globalThis, 'window', originalWindow)
    else delete globalThis.window
  }
}

// prettier-ignore
test('home route renders the calendar shell before data arrives', () => {
  const html = renderPage('/')
  assert.match(html, /Daily recording/)
  for (const day of ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']) assert.ok(html.includes(day), day)
  const buttons = html.match(/<button\b[^>]*>/g) ?? []
  const nav = buttons.filter((button) => /aria-label="(Previous|Next) month"/.test(button))
  const dayCells = buttons.filter((button) => !nav.includes(button))
  assert.deepEqual([nav.length, dayCells.length >= 28, dayCells.every((cell) => cell.includes('disabled'))], [2, true, true])
})

// prettier-ignore
test('catalog and leaderboard routes render their shells and active navigation', () => {
  for (const [path, heading, loading] of [['/challenges', 'All Challenges', /Loading challenges/], ['/leaderboard', 'Leaderboard', /Loading leaderboard/]]) {
    const html = renderPage(path)
    assert.match(html, new RegExp(`<h1[^>]*>${heading}</h1>`), path)
    assert.match(html, new RegExp(`href="${path}"[^>]*aria-current="page"`), path)
    assert.match(html, loading, path)
    assert.doesNotMatch(html, /Daily recording|View Full Leaderboard/, path)
  }
})

// prettier-ignore
test('login, signup, and profile routes render their forms while the session is unknown', () => {
  for (const path of ['/login', '/signup', '/profile']) {
    const html = renderPage(path)
    assert.match(html, /name="username"/, path)
    assert.match(html, /name="password"/, path)
    if (path === '/signup') { assert.match(html, /name="confirmation"/); assert.match(html, /<select[^>]*name="group_id"/) }
    else assert.doesNotMatch(html, /name="group_id"/)
  }
})

// prettier-ignore
test('direct challenge and results visits render their loading shells', () => {
  assert.match(renderPage('/challenges/charged-twice'), /Checking your account before starting/)
  assert.match(renderPage('/challenges/charged-twice/complete'), /Loading your result/)
})

// prettier-ignore
test('avatar uses the bundled fallback and hides decorative images', () => {
  const fallback = renderToStaticMarkup(createElement(Avatar, { avatar: { id: null, label: 'Default', assetUrl: null } }))
  assert.match(fallback, /src="data:image\/svg\+xml/)
  assert.match(fallback, /alt="Default avatar"/)
  const decorative = renderToStaticMarkup(createElement(Avatar, { avatar: { id: 'summer', label: 'Fox', assetUrl: '/static/users/avatars/summer.svg?v=1' }, decorative: true }))
  assert.match(decorative, /src="\/static\/users\/avatars\/summer\.svg\?v=1"/)
  assert.match(decorative, /alt=""/)
  assert.match(decorative, /aria-hidden="true"/)
})
