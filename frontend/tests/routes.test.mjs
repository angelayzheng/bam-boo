import assert from 'node:assert/strict'
import test from 'node:test'
import {
  challengePath,
  getRoute,
  parseChallengePath,
  resultsPath,
} from '../src/routes.ts'

// prettier-ignore
test('resolves static, trailing-slash, challenge, results, and unknown routes', () => {
  const routes = { '/': 'home', '/login': 'login', '/signup': 'signup', '/profile': 'profile', '/challenges': 'challenges', '/challenges/': 'challenges', '/leaderboard': 'leaderboard', '/leaderboard/': 'leaderboard', '/challenges/forgot-password-x3': 'challenge', '/challenges/charged-twice/': 'challenge', '/challenges/charged-twice/complete': 'results', '/challenges/charged-twice/complete/': 'results', '/challenges/foo/bar': 'home', '/challenges/bad%': 'home', '/unknown': 'home' }
  for (const [path, expected] of Object.entries(routes)) assert.equal(getRoute(path), expected, path)
  assert.equal(getRoute(challengePath('charged-twice')), 'challenge')
  assert.equal(getRoute(resultsPath('charged-twice')), 'results')
})

// prettier-ignore
test('parses slugs, completion flags, and encoded characters', () => {
  const cases = [[challengePath('charged-twice'), { slug: 'charged-twice', results: false }], [challengePath('charged twice'), { slug: 'charged twice', results: false }], ['/challenges/forgot%2Dpassword', { slug: 'forgot-password', results: false }], [resultsPath('charged-twice'), { slug: 'charged-twice', results: true }], ['/challenges/charged-twice/complete/', { slug: 'charged-twice', results: true }], ['/challenges/', null], ['/challenges', null]]
  for (const [path, expected] of cases) assert.deepEqual(parseChallengePath(path), expected, path)
})
