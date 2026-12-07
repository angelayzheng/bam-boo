import assert from 'node:assert/strict'
import test from 'node:test'
import { AdvanceConversationInteractor } from '../src/challenge/useCases/advanceConversation/advanceConversationInteractor.ts'
import {
  choice,
  conversationSnapshot as snapshot,
  turn,
} from './support/fixtures.mjs'
import { recordingOutput, sessionStoreFor } from './support/fakes.mjs'

function make(gateway, initial = snapshot()) {
  const output = recordingOutput()
  const interactor = new AdvanceConversationInteractor(
    sessionStoreFor(initial),
    gateway,
    output,
  )
  return { output, interactor }
}

const signal = () => new AbortController().signal
const finished = () =>
  snapshot({ choices: [], conversation: [turn('c1', 'question')] })

test('selecting and sending a choice updates the conversation and chains audio', async () => {
  const { output, interactor } = make({
    chooseResponse: async (attemptId, choiceId, requestSignal) => {
      assert.equal(attemptId, 'attempt-1')
      assert.equal(choiceId, '0')
      assert.ok(requestSignal instanceof AbortSignal)
      return snapshot({
        conversation: [
          turn('c1', 'question'),
          turn('a1', 'response'),
          turn('c2', 'question'),
        ],
        choices: [choice('a4', '0')],
      })
    },
  })
  interactor.selectChoice({ choiceId: '0' })
  await interactor.sendChoice({ signal: signal() })
  const state = output.outputs.at(-1).session
  assert.deepEqual(
    state.conversation.map(({ id }) => id),
    ['c1', 'a1', 'c2'],
  )
  assert.equal(state.activeAudio, '/media/a1.txt')
  assert.equal(state.selectedChoiceId, null)
  assert.equal(state.choicePending, false)
})

test('invalid choices and sends without a selection are ignored', async () => {
  const { output, interactor } = make({
    chooseResponse: async () => snapshot(),
  })
  assert.throws(
    () => interactor.selectChoice({ choiceId: '9' }),
    /current conversation turn/,
  )
  await interactor.sendChoice({ signal: signal() })
  assert.equal(output.outputs.length, 0)
})

test('a choice failure stays on the conversation stage with an error', async () => {
  const { output, interactor } = make({
    chooseResponse: async () => {
      throw new Error('The selected choice is unavailable.')
    },
  })
  interactor.selectChoice({ choiceId: '0' })
  await interactor.sendChoice({ signal: signal() })
  const state = output.outputs.at(-1).session
  assert.equal(state.choicePending, false)
  assert.equal(state.choiceError, 'The selected choice is unavailable.')
})

test('continue is guarded until the conversation is finished', async () => {
  let calls = 0
  const blocked = make({
    continueConversation: async () => {
      calls += 1
      return snapshot({ stage: 'action' })
    },
  })
  await blocked.interactor.continueToAction({ signal: signal() })
  assert.equal(calls, 0)
  assert.equal(blocked.output.outputs.length, 0)

  const opened = make(
    {
      continueConversation: async (attemptId, requestSignal) => {
        assert.equal(attemptId, 'attempt-1')
        assert.ok(requestSignal instanceof AbortSignal)
        return snapshot({ stage: 'action', choices: [] })
      },
    },
    finished(),
  )
  await opened.interactor.continueToAction({ signal: signal() })
  const state = opened.output.outputs.at(-1).session
  assert.equal(state.stage, 'action')
  assert.equal(state.continuePending, false)
  assert.equal(state.activeAudio, '')
})

test('audio endings chain to the next turn and clear at the end', () => {
  const { output, interactor } = make(
    { chooseResponse: async () => snapshot() },
    snapshot({
      conversation: [
        turn('c1', 'question'),
        turn('a1', 'response'),
        turn('c2', 'question'),
      ],
      choices: [],
    }),
  )
  interactor.audioEnded({ transcriptUrl: '/media/c1.txt' })
  assert.equal(output.outputs.at(-1).session.activeAudio, '/media/a1.txt')
  interactor.audioEnded({ transcriptUrl: '/media/a1.txt' })
  assert.equal(output.outputs.at(-1).session.activeAudio, '/media/c2.txt')
  interactor.audioEnded({ transcriptUrl: '/media/c2.txt' })
  assert.equal(output.outputs.at(-1).session.activeAudio, '')
})
