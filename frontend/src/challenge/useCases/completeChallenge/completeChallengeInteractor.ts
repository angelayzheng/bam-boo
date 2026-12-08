import type { AttemptSnapshot } from '../../../entities/types'
import type { SessionStore } from '../sessionStore.ts'
import type {
  ActionInputData,
  CompleteChallengeInputBoundary,
  CompleteChallengeInputData,
} from './completeChallengeBoundaries'
import type { ChallengeOutputBoundary } from '../../boundaries/challengeOutputBoundary'
import type {
  AttemptGateway,
  AttemptStorage,
} from '../../boundaries/dataAccessInterfaces'

export class CompleteChallengeInteractor implements CompleteChallengeInputBoundary {
  private readonly store: SessionStore
  private readonly gateway: AttemptGateway
  private readonly output: ChallengeOutputBoundary
  private readonly storage: AttemptStorage
  private submitting = false

  constructor(
    store: SessionStore,
    gateway: AttemptGateway,
    output: ChallengeOutputBoundary,
    storage: AttemptStorage,
  ) {
    this.store = store
    this.gateway = gateway
    this.output = output
    this.storage = storage
  }

  setAction(input: ActionInputData): void {
    const session = this.store.get()
    if (!session) return
    session.changeAction(input.action)
    this.output.present({ status: 'ready', session: session.snapshot() })
  }

  async execute(input: CompleteChallengeInputData): Promise<void> {
    const session = this.store.get()
    if (!session) return
    const state = session.snapshot()
    if (
      this.submitting ||
      state.stage !== 'action' ||
      !state.nextAction.trim()
    ) {
      return
    }

    this.submitting = true
    this.output.present({
      status: 'ready',
      session: session.snapshot(),
      pending: 'action',
    })
    try {
      const snapshot = await this.gateway.submitAction(
        state.attemptId,
        state.nextAction,
        input.signal,
      )
      if (input.signal.aborted) return
      this.complete(snapshot)
    } catch (error) {
      if (input.signal.aborted) return

      try {
        const snapshot = await this.gateway.load(state.attemptId, input.signal)
        if (input.signal.aborted) return
        if (snapshot?.stage === 'completed') {
          this.complete(snapshot)
          return
        }
      } catch {
        if (input.signal.aborted) return
      }

      this.output.present({
        status: 'ready',
        session: session.snapshot(),
        errors: {
          action:
            error instanceof Error
              ? error.message
              : 'Could not submit your action. Please try again.',
        },
      })
    } finally {
      this.submitting = false
    }
  }

  private complete(snapshot: AttemptSnapshot): void {
    const session = this.store.get()
    if (!session) return
    session.recordActionResult(snapshot)
    const result = session.buildResult()
    this.storage.clear(session.snapshot().challenge.slug)
    this.output.present({
      status: 'complete',
      session: session.snapshot(),
      result,
    })
  }
}
