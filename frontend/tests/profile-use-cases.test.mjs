import assert from 'node:assert/strict'
import test from 'node:test'
import { LoadUserProfileInteractor } from '../src/profile/useCases/loadUserProfile/loadUserProfileInteractor.ts'

const summary = (slug, name, challengeDate) => ({
  name,
  slug,
  challenge_date: challengeDate,
  difficulty: 1,
  category: 'demo',
})
const profile = {
  userId: 7,
  username: 'ada',
  avatar: 'summer',
  totalScore: 3,
  completedChallenges: 1,
  scores: { demo: 3 },
}
const signal = () => new AbortController().signal
const recorder = () => {
  const outputs = []
  return { outputs, boundary: { present: (output) => outputs.push(output) } }
}

// prettier-ignore
test('loadUserProfile presents the profile with joined progress and errors', async () => {
  const ready = recorder()
  await new LoadUserProfileInteractor({ async loadProfile() { return profile } }, ready.boundary).execute({ userId: 7, summaries: [summary('demo', 'Demo challenge', '2026-11-17')], signal: signal() })
  assert.equal(ready.outputs[0].status, 'ready')
  assert.equal(ready.outputs[0].profile, profile)
  assert.deepEqual([ready.outputs[0].progress.scores[0].name, ready.outputs[0].progress.scores[0].score], ['Demo challenge', 3])
  const failed = recorder()
  await new LoadUserProfileInteractor({ async loadProfile() { throw new Error('profile unavailable') } }, failed.boundary).execute({ userId: 7, summaries: [], signal: signal() })
  assert.deepEqual(failed.outputs, [{ status: 'error', message: 'profile unavailable' }])
})

// prettier-ignore
test('loadUserProfile skips aborted requests', async () => {
  const aborted = recorder()
  const controller = new AbortController(); controller.abort()
  await new LoadUserProfileInteractor({ async loadProfile() { assert.fail('should not load an aborted profile') } }, aborted.boundary).execute({ userId: 7, summaries: [], signal: controller.signal })
  assert.equal(aborted.outputs.length, 0)
})
