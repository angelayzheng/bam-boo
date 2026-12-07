import assert from 'node:assert/strict'
import test from 'node:test'
import { result } from './support/fixtures.mjs'
import {
  initialResultClaimViewModel,
  initialResultsViewModel,
  toResultClaimViewModel,
  toResultsViewModel,
  unavailableResultsViewModel,
} from '../src/results/viewModels/resultsViewModel.ts'

test('loading and unavailable view models carry display messages', () => {
  assert.deepEqual(initialResultsViewModel(), {
    status: 'loading',
    message: 'Loading your result…',
  })
  assert.deepEqual(unavailableResultsViewModel('Gone'), {
    status: 'unavailable',
    message: 'Gone',
  })
})

test('a completed result maps to stars, heading, date, and achievements', () => {
  const viewModel = toResultsViewModel(result())
  assert.equal(viewModel.status, 'ready')
  assert.equal(viewModel.challengeName, 'Forgot Password x3')
  assert.equal(viewModel.dateLabel, 'Thursday, October 15, 2026')
  assert.equal(viewModel.heading, 'Beautifully handled.')
  assert.deepEqual(viewModel.stars, [true, true, true])
  assert.deepEqual(viewModel.achievements, [
    {
      earned: true,
      title: 'Read the tone',
      detail: 'You recognized the customer’s emotional tone.',
    },
    {
      earned: true,
      title: 'Quick instinct',
      detail: 'First answer in 8 seconds.',
    },
    {
      earned: true,
      title: 'Correct next step',
      detail: 'You identified the next step: reset password.',
    },
  ])
})

test('partial results expose missed achievements and the lower heading', () => {
  const viewModel = toResultsViewModel(
    result({
      toneCorrect: false,
      toneTime: 14.6,
      toneSpeedCorrect: false,
      actionCorrect: false,
      score: 0,
    }),
  )
  assert.equal(viewModel.heading, 'Good work. Keep listening.')
  assert.equal(viewModel.starCount, 0)
  assert.deepEqual(viewModel.stars, [false, false, false])
  assert.deepEqual(viewModel.achievements, [
    {
      earned: false,
      title: 'Read the tone',
      detail: 'Your answer did not match the customer’s emotional tone.',
    },
    {
      earned: false,
      title: 'Quick instinct',
      detail:
        'First answer in 15 seconds. Submit before the opening dialogue ends.',
    },
    {
      earned: false,
      title: 'Correct next step',
      detail: 'Expected next step: reset password.',
    },
  ])
})

test('claim view models expose the correct actions for each state', () => {
  assert.deepEqual(initialResultClaimViewModel(), {
    status: 'checking',
    message: 'Checking your account before saving…',
    showLogin: false,
    showProfile: false,
    canRetry: false,
  })

  const states = [
    [
      { status: 'guest' },
      'Your result is kept in this browser session.',
      { showLogin: true },
    ],
    [{ status: 'saving' }, 'Saving your score…', {}],
    [
      { status: 'saved', result: result(), claimed: true },
      'Score saved to your profile. Your best score counts.',
      { showProfile: true },
    ],
    [
      { status: 'error', message: 'Could not save your score.' },
      'Could not save your score.',
      { canRetry: true },
    ],
    [
      { status: 'other-account' },
      'This result belongs to another session. Retry the challenge to save a score to this account.',
      {},
    ],
    [
      { status: 'invalid' },
      'This result has no completion details. Retry the challenge to record a new completion.',
      {},
    ],
    [
      { status: 'unauthorized' },
      'Your session expired. Log in to save your score.',
      { showLogin: true },
    ],
  ]

  for (const [input, message, flags] of states) {
    const viewModel = toResultClaimViewModel(input)
    assert.equal(viewModel.status, input.status)
    assert.equal(viewModel.message, message)
    assert.equal(viewModel.showLogin, flags.showLogin ?? false)
    assert.equal(viewModel.showProfile, flags.showProfile ?? false)
    assert.equal(viewModel.canRetry, flags.canRetry ?? false)
  }
})
