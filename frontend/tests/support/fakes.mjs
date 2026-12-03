import { ChallengeSession } from '../../src/entities/challengeSession.ts'
import { createSessionStore } from '../../src/challenge/useCases/sessionStore.ts'

export function recordingOutput() {
  const outputs = []
  return {
    outputs,
    present(output) {
      outputs.push(output)
    },
  }
}

export function sessionStoreFor(snapshot) {
  const store = createSessionStore()
  store.set(new ChallengeSession(snapshot))
  return store
}
