import assert from 'node:assert/strict'
import test from 'node:test'
import { ChallengeSession } from '../src/entities/challengeSession.ts'
import { SubmitToneInteractor } from '../src/challenge/useCases/submitTone/submitToneInteractor.ts'
import { createSessionStore } from '../src/challenge/useCases/sessionStore.ts'

const challenge = {
  name: 'Forgot Password x3',
  slug: 'forgot-password-x3',
  challenge_date: '2026-10-15',
  difficulty: 1,
  category: 'account',
}

const opening = {
  id: 'c1',
  type: 'question',
  transcriptUrl: '/media/c1.txt',
  audioUrl: '/media/c1.mp3',
  text: 'Customer opening',
}

const snapshot = (overrides = {}) => ({
  attemptId: 'attempt-1',
  stage: 'tone',
  challenge,
  opening,
  conversation: [],
  choices: [],
  toneCorrect: null,
  toneTime: null,
  toneSpeedCorrect: null,
  toneSimilarity: null,
  actionCorrect: null,
  score: null,
  requiredAction: null,
  completedAt: null,
  ...overrides,
})

class FakeOutputBoundary {
  constructor() {
    this.outputs = []
  }
  present(output) {
    this.outputs.push(output)
  }
}

function make(gateway) {
  const output = new FakeOutputBoundary()
  const store = createSessionStore()
  store.set(new ChallengeSession(snapshot()))
  const interactor = new SubmitToneInteractor(store, gateway, output)
  return { output, store, interactor }
}

test('grades the tone through the attempt and applies the conversation snapshot', async () => {
  const { output, store, interactor } = make({
    submitTone: async (attemptId, answer, signal) => {
      assert.equal(attemptId, 'attempt-1')
      assert.equal(answer, 'concerned')
      assert.ok(signal instanceof AbortSignal)
      return snapshot({
        stage: 'conversation',
        conversation: [opening],
        toneCorrect: true,
        toneTime: 3.4,
        toneSpeedCorrect: true,
        toneSimilarity: 0.8,
      })
    },
  })
  await interactor.execute({
    answer: 'concerned',
    signal: new AbortController().signal,
  })
  assert.deepEqual(
    output.outputs.map((output) => output.pending),
    ['tone', undefined],
  )
  const final = output.outputs.at(-1).session
  assert.equal(final.stage, 'conversation')
  assert.equal(final.toneCorrect, true)
  assert.equal(final.toneTime, 3.4)
  assert.equal(final.toneSpeedCorrect, true)
  assert.equal(output.outputs.at(-1).errors, undefined)
  assert.equal(store.get().snapshot().stage, 'conversation')
})

test('an incorrect tone keeps the session on the tone step for retry', async () => {
  const { output, store, interactor } = make({
    submitTone: async () =>
      snapshot({
        stage: 'tone',
        toneCorrect: false,
        toneTime: 3.4,
        toneSpeedCorrect: true,
        toneSimilarity: 0.2,
      }),
  })
  await interactor.execute({
    answer: 'calm',
    signal: new AbortController().signal,
  })
  const final = output.outputs.at(-1).session
  assert.equal(final.stage, 'tone')
  assert.equal(output.outputs.at(-1).pending, undefined)
  assert.equal(final.toneCorrect, false)
  assert.equal(output.outputs.at(-1).errors, undefined)
  assert.equal(store.get().snapshot().stage, 'tone')
})

test('a scoring failure stays on the tone step with a retryable message', async () => {
  const { output, interactor } = make({
    submitTone: async () => {
      throw new Error('Tone scoring is unavailable. Please try again.')
    },
  })
  await interactor.execute({
    answer: 'calm',
    signal: new AbortController().signal,
  })
  const final = output.outputs.at(-1).session
  assert.equal(final.stage, 'tone')
  assert.equal(output.outputs.at(-1).pending, undefined)
  assert.equal(
    output.outputs.at(-1).errors.tone,
    'Tone scoring is unavailable. Please try again.',
  )
})

test('unknown errors fall back to the generic tone message', async () => {
  const { output, interactor } = make({
    submitTone: async () => {
      throw 'boom'
    },
  })
  await interactor.execute({
    answer: 'calm',
    signal: new AbortController().signal,
  })
  assert.equal(
    output.outputs.at(-1).errors.tone,
    'Tone scoring failed. Please try again.',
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
  assert.equal(output.outputs[0].pending, 'tone')
})

test('a cancelled submission does not keep the pending state on later updates', async () => {
  const controller = new AbortController()
  const { output, interactor } = make({
    submitTone: async () => {
      controller.abort()
      throw new Error('aborted')
    },
  })
  await interactor.execute({ answer: 'calm', signal: controller.signal })
  assert.equal(output.outputs.at(-1).pending, 'tone')

  interactor.setTone({ answer: 'calm again' })
  assert.equal(output.outputs.at(-1).pending, undefined)
})

test('setTone normalizes the answer through the entity', () => {
  const { output, interactor } = make({
    submitTone: async () => snapshot(),
  })
  interactor.setTone({ answer: 'frustrated and tired today' })
  assert.equal(output.outputs.at(-1).session.tone, 'frustrated and')
})

test('typing during a pending tone submission preserves the pending state', async () => {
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
  const request = interactor.execute({
    answer: 'calm',
    signal: new AbortController().signal,
  })
  interactor.setTone({ answer: 'concerned' })

  const latest = output.outputs.at(-1)
  assert.equal(latest.pending, 'tone')
  assert.equal(latest.session.tone, 'concerned')

  release()
  await request
  assert.equal(output.outputs.at(-1).pending, undefined)
})

test('a tone error stays visible until the next submission', async () => {
  const { output, interactor } = make({
    submitTone: async () => {
      throw new Error('Tone scoring is unavailable. Please try again.')
    },
  })
  await interactor.execute({
    answer: 'calm',
    signal: new AbortController().signal,
  })

  interactor.setTone({ answer: 'calm again' })
  assert.equal(output.outputs.at(-1).pending, undefined)
  assert.equal(
    output.outputs.at(-1).errors.tone,
    'Tone scoring is unavailable. Please try again.',
  )
})

test('a new attempt starts without the previous tone error', async () => {
  const { output, store, interactor } = make({
    submitTone: async () => {
      throw new Error('Tone scoring is unavailable. Please try again.')
    },
  })
  await interactor.execute({
    answer: 'calm',
    signal: new AbortController().signal,
  })

  store.set(new ChallengeSession(snapshot({ attemptId: 'attempt-2' })))
  interactor.setTone({ answer: 'calm' })
  assert.equal(output.outputs.at(-1).pending, undefined)
  assert.equal(output.outputs.at(-1).errors, undefined)
})

test('a pending submission cannot be started twice', async () => {
  let calls = 0
  let release
  const pending = new Promise((resolve) => {
    release = resolve
  })
  const { output, interactor } = make({
    submitTone: async () => {
      calls += 1
      await pending
      return snapshot({ stage: 'conversation', conversation: [opening] })
    },
  })
  const first = interactor.execute({
    answer: 'calm',
    signal: new AbortController().signal,
  })
  await interactor.execute({
    answer: 'calm',
    signal: new AbortController().signal,
  })
  release()
  await first
  assert.equal(calls, 1)
  assert.equal(output.outputs.length, 2)
})

test('a non-tone stage cannot submit another tone', async () => {
  let calls = 0
  const output = new FakeOutputBoundary()
  const store = createSessionStore()
  store.set(
    new ChallengeSession(
      snapshot({ stage: 'conversation', conversation: [opening] }),
    ),
  )
  const interactor = new SubmitToneInteractor(
    store,
    {
      submitTone: async () => {
        calls += 1
        return snapshot()
      },
    },
    output,
  )
  await interactor.execute({
    answer: 'calm',
    signal: new AbortController().signal,
  })
  assert.equal(calls, 0)
  assert.equal(output.outputs.length, 0)
})
