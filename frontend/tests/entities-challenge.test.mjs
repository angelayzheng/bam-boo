import assert from 'node:assert/strict'
import test from 'node:test'
import { ChallengeSession } from '../src/entities/challengeSession.ts'
import {
  challenge,
  choice,
  completedSnapshot,
  snapshot,
  turn,
} from './support/fixtures.mjs'

const session = (overrides) => new ChallengeSession(snapshot(overrides))

test('tone success starts from the server snapshot and clears pending state', () => {
  const current = session()
  assert.equal(current.snapshot().stage, 'tone')
  assert.equal(current.snapshot().tonePending, false)
  current.changeTone('very calm')
  current.beginToneSubmission()
  assert.equal(current.snapshot().tonePending, true)

  const option = choice('a1', '0')
  current.recordToneSuccess(
    snapshot({
      stage: 'conversation',
      conversation: [turn('c1', 'question', 'Customer opening')],
      choices: [option],
      toneCorrect: true,
    }),
  )
  const state = current.snapshot()
  assert.equal(state.tonePending, false)
  assert.equal(state.stage, 'conversation')
  assert.equal(state.toneCorrect, true)
  assert.deepEqual(state.choices, [option])
})

test('choice selection is validated and success appends the branch audio', () => {
  const option = choice('a1', '0')
  const current = session({
    stage: 'conversation',
    conversation: [turn('c1', 'question')],
    choices: [option],
  })
  assert.throws(() => current.selectChoice('9'), /current conversation turn/)
  current.selectChoice('0')
  assert.equal(current.snapshot().selectedChoiceId, '0')

  current.beginChoiceSubmission()
  current.recordChoiceSuccess(
    snapshot({
      stage: 'conversation',
      conversation: [
        turn('c1', 'question'),
        turn('a1', 'response'),
        turn('c2', 'question'),
      ],
      choices: [],
    }),
  )
  const state = current.snapshot()
  assert.equal(state.choicePending, false)
  assert.deepEqual(
    state.conversation.map(({ id }) => id),
    ['c1', 'a1', 'c2'],
  )
  assert.equal(state.activeAudio, '/media/a1.txt')
  assert.equal(state.selectedChoiceId, null)
})

test('a completed snapshot builds the result the results page uses', () => {
  const current = session({
    stage: 'action',
    conversation: [turn('c1', 'question'), turn('a1', 'response')],
  })
  current.changeAction('I will reset the customer’s password.')
  current.beginActionSubmission()
  current.recordActionResult(completedSnapshot())
  assert.deepEqual(current.buildResult(), {
    attemptId: 'attempt-1',
    challenge,
    completedAt: '2026-11-11T12:00:00+00:00',
    toneCorrect: true,
    toneTime: 6,
    toneSpeedCorrect: true,
    toneSimilarity: 0.8,
    actionCorrect: true,
    score: 3,
    requiredAction: 'reset password',
    userId: null,
    saved: false,
  })
})

test('an incomplete session cannot build a result', () => {
  assert.throws(() => session().buildResult(), /not complete/)
})
