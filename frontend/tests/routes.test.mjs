import assert from 'node:assert/strict'
import test from 'node:test'
import {
  challengePath,
  getRoute,
  parseChallengePath,
  resultsPath,
} from '../src/routes.ts'

test('static routes resolve with or without trailing slash', () => {
  for (const [path, route] of [
    ['/', 'home'],
    ['/login', 'login'],
    ['/signup', 'signup'],
    ['/profile', 'profile'],
    ['/challenges', 'challenges'],
    ['/challenges/', 'challenges'],
    ['/leaderboard', 'leaderboard'],
    ['/leaderboard/', 'leaderboard'],
    ['/unknown', 'home'],
  ]) {
    assert.equal(getRoute(path), route, path)
  }
})

test('challenge and results routes accept valid slugs and trailing slashes', () => {
  for (const [path, route] of [
    ['/challenges/forgot-password-x3', 'challenge'],
    ['/challenges/charged-twice/', 'challenge'],
    ['/challenges/charged-twice/complete', 'results'],
    ['/challenges/charged-twice/complete/', 'results'],
    [challengePath('charged-twice'), 'challenge'],
    [resultsPath('charged-twice'), 'results'],
  ]) {
    assert.equal(getRoute(path), route, path)
  }
})

test('invalid challenge routes fall back home', () => {
  for (const path of [
    '/challenges/foo/bar',
    '/challenges/charged-twice/extra',
    '/challenges/bad%',
    '/challenges/charged%20twice',
    '/challenges/charged%2Ftwice',
    '/challenges/forgot%2Dpassword',
  ]) {
    assert.equal(getRoute(path), 'home', path)
  }
})

test('parseChallengePath extracts slugs, completion, and trailing slashes', () => {
  for (const [path, expected] of [
    ['/challenges/charged-twice', { slug: 'charged-twice', results: false }],
    ['/challenges/charged-twice/', { slug: 'charged-twice', results: false }],
    [
      '/challenges/charged-twice/complete',
      { slug: 'charged-twice', results: true },
    ],
    [
      '/challenges/charged-twice/complete/',
      { slug: 'charged-twice', results: true },
    ],
    ['/challenges/', null],
    ['/challenges', null],
    ['/challenges/charged%20twice', null],
    ['/challenges/foo/bar', null],
  ]) {
    assert.deepEqual(parseChallengePath(path), expected, path)
  }
})
