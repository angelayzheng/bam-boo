import assert from 'node:assert/strict'
import test from 'node:test'
import { ChallengeSession } from '../src/entities/challengeSession.ts'
import { toChallengeViewModel } from '../src/challenge/viewModels/challengeViewModel.ts'
import { challenge, choice, snapshot, turn } from './support/fixtures.mjs'

const viewModelFor = (snapshotValue, mutate) => {
  const session = new ChallengeSession(snapshotValue)
  if (mutate) mutate(session)
  return toChallengeViewModel({
    status: snapshotValue.stage === 'completed' ? 'complete' : 'ready',
    session: session.snapshot(),
  })
}

test('loading and error outputs remain display-only defaults', () => {
  assert.equal(toChallengeViewModel(null).status, 'loading')
  const error = toChallengeViewModel({ status: 'error', message: 'Nope' })
  assert.equal(error.status, 'error')
  assert.equal(error.message, 'Nope')
  assert.equal(error.name, null)
})

test('the tone stage exposes the opening and first step', () => {
  const viewModel = viewModelFor(snapshot())
  assert.equal(viewModel.name, challenge.name)
  assert.equal(viewModel.category, challenge.category)
  assert.equal(viewModel.stage, 'tone')
  assert.equal(viewModel.dateLabel, 'Thursday, October 15, 2026')
  assert.deepEqual(viewModel.opening, {
    key: '/media/c1.txt',
    type: 'question',
    text: 'Customer opening',
    transcriptUrl: '/media/c1.txt',
    audioUrl: '/media/c1.mp3',
  })
  assert.deepEqual(viewModel.path, [])
  assert.equal(viewModel.stepNumber, 1)
  assert.equal(viewModel.progressPercent, 33)
})

test('conversation snapshots map choices, selection, and the continue state', () => {
  const viewModel = viewModelFor(
    snapshot({
      stage: 'conversation',
      conversation: [turn('c1', 'question', 'Customer opening')],
      choices: [choice('a1', '0', 'Agent reply'), choice('a2', '1', 'Other')],
      toneCorrect: true,
      toneTime: 4.6,
      toneSpeedCorrect: true,
    }),
    (session) => session.selectChoice('0'),
  )
  assert.equal(viewModel.stage, 'response')
  assert.equal(viewModel.stepNumber, 2)
  assert.equal(viewModel.progressPercent, 67)
  assert.equal(viewModel.toneTime, 5)
  assert.equal(viewModel.toneCorrect, true)
  assert.deepEqual(viewModel.options, [
    { key: '0', text: 'Agent reply', selected: true },
    { key: '1', text: 'Other', selected: false },
  ])
  assert.equal(viewModel.conversationFinished, false)

  const terminal = viewModelFor(
    snapshot({
      stage: 'conversation',
      conversation: [turn('c1', 'question')],
      choices: [],
    }),
  )
  assert.equal(terminal.conversationFinished, true)
})

test('pending and error flags are presentation values, not domain objects', () => {
  const session = new ChallengeSession(
    snapshot({
      stage: 'conversation',
      conversation: [turn('c1', 'question')],
      choices: [choice('a1', '0')],
    }),
  ).snapshot()
  const failed = toChallengeViewModel({
    status: 'ready',
    session,
    errors: { choice: 'Could not send your response.' },
  })
  assert.equal(failed.choicePending, false)
  assert.equal(failed.choiceError, 'Could not send your response.')
  assert.equal('session' in failed, false)
  assert.equal('challenge' in failed, false)
  assert.equal('result' in failed, false)

  const pending = toChallengeViewModel({
    status: 'ready',
    session,
    pending: 'choice',
  })
  assert.equal(pending.choicePending, true)
  assert.equal(pending.choiceError, '')
})

test('action snapshots expose the completion step and draft', () => {
  const action = viewModelFor(
    snapshot({ stage: 'action', conversation: [turn('c1', 'question')] }),
    (session) => session.changeAction('Reset the password.'),
  )
  assert.equal(action.stage, 'action')
  assert.equal(action.stepNumber, 3)
  assert.equal(action.progressPercent, 100)
  assert.equal(action.nextAction, 'Reset the password.')
})
