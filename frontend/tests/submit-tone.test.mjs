import assert from 'node:assert/strict'
import test from 'node:test'
import { SubmitToneInteractor } from '../src/challenge/useCases/submitTone/submitToneInteractor.ts'
import { opening, snapshot } from './support/fixtures.mjs'
import { recordingOutput, sessionStoreFor } from './support/fakes.mjs'

function make(gateway, initial = snapshot()) {
  const output = recordingOutput()
  const store = sessionStoreFor(initial)
  const interactor = new SubmitToneInteractor(store, gateway, output)
  return { output, store, interactor }
}

const run = (interactor, answer = 'concerned') =>
  interactor.execute({ answer, signal: new AbortController().signal })

const outcomes = [
  [
    'grades the tone and applies the conversation snapshot',
    snapshot({
      stage: 'conversation',
      conversation: [opening],
      toneCorrect: true,
    }),
    'conversation',
  ],
  [
    'an incorrect tone stays on the tone step for retry',
    snapshot({ stage: 'tone', toneCorrect: false }),
    'tone',
  ],
]

for (const [name, response, stage] of outcomes) {
  test(name, async () => {
    const { output, store, interactor } = make({
      submitTone: async (attemptId, answer, signal) => {
        assert.equal(attemptId, 'attempt-1')
        assert.equal(answer, 'concerned')
        assert.ok(signal instanceof AbortSignal)
        return response
      },
    })
    await run(interactor)
    assert.deepEqual(
      output.outputs.map(({ session }) => session.tonePending),
      [true, false],
    )
    const final = output.outputs.at(-1).session
    assert.equal(final.stage, stage)
    assert.equal(final.tonePending, false)
    assert.equal(final.toneError, '')
    assert.equal(store.get().snapshot().stage, stage)
  })
}

test('a scoring failure stays on the tone step with a retryable message', async () => {
  const { output, interactor } = make({
    submitTone: async () => {
      throw new Error('Tone scoring is unavailable. Please try again.')
    },
  })
  await run(interactor, 'calm')
  const final = output.outputs.at(-1).session
  assert.equal(final.stage, 'tone')
  assert.equal(final.tonePending, false)
  assert.equal(
    final.toneError,
    'Tone scoring is unavailable. Please try again.',
  )
})

test('a cancelled request presents nothing beyond the pending state', async () => {
  const controller = new AbortController()
  const { output, interactor } = make({
    submitTone: async () => {
      controller.abort()
      throw new Error('aborted')
    },
  })
  await interactor.execute({ answer: 'calm', signal: controller.signal })
  assert.equal(output.outputs.length, 1)
  assert.equal(output.outputs[0].session.tonePending, true)
})

test('a pending submission cannot be started twice', async () => {
  let release
  const pending = new Promise((resolve) => {
    release = resolve
  })
  const { output, interactor } = make({
    submitTone: async () => {
      await pending
      return snapshot({ stage: 'conversation', conversation: [opening] })
    },
  })
  const first = run(interactor, 'calm')
  await run(interactor, 'calm')
  release()
  await first
  assert.equal(output.outputs.length, 2)
})

test('a non-tone stage cannot submit another tone', async () => {
  const { output, interactor } = make(
    { submitTone: async () => snapshot() },
    snapshot({ stage: 'conversation', conversation: [opening] }),
  )
  await run(interactor, 'calm')
  assert.equal(output.outputs.length, 0)
})
