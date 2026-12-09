import type { AttemptSnapshot } from '../../../entities/types'
import type { ChallengeSession } from '../../../entities/challengeSession.ts'
import type { SessionStore } from '../sessionStore.ts'
import type {
  ActionInputData,
  CompleteChallengeInputBoundary,
  CompleteChallengeInputData,
} from './completeChallengeBoundaries'
import type {
  ChallengeOutputBoundary,
  ChallengePending,
} from '../../boundaries/challengeOutputBoundary'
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
  private pending: ChallengePending | null = null
  private actionError = ''
  private attemptId: string | null = null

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
    this.alignToSession(session)
    session.changeAction(input.action)
    this.present(session)
  }

  async execute(input: CompleteChallengeInputData): Promise<void> {
    const session = this.store.get()
    if (!session) return
    this.alignToSession(session)
    const state = session.snapshot()
    if (
      this.submitting ||
      state.stage !== 'action' ||
      !state.nextAction.trim()
    ) {
      return
    }

    this.submitting = true
    this.pending = 'action'
    this.actionError = ''
    this.present(session)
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

      this.pending = null
      this.actionError =
        error instanceof Error
          ? error.message
          : 'Could not submit your action. Please try again.'
      this.present(session)
    } finally {
      this.submitting = false
      if (this.pending === 'action') this.pending = null
    }
  }

  private complete(snapshot: AttemptSnapshot): void {
    const session = this.store.get()
    if (!session) return
    session.recordActionResult(snapshot)
    const result = session.buildResult()
    this.pending = null
    this.actionError = ''
    this.storage.clear(session.snapshot().challenge.slug)
    this.output.present({
      status: 'complete',
      session: session.snapshot(),
      result,
    })
  }

  private present(session: ChallengeSession): void {
    this.output.present({
      status: 'ready',
      session: session.snapshot(),
      ...(this.pending ? { pending: this.pending } : {}),
      ...(this.actionError ? { errors: { action: this.actionError } } : {}),
    })
  }

  private alignToSession(session: ChallengeSession): void {
    const attemptId = session.snapshot().attemptId
    if (attemptId === this.attemptId) return
    this.attemptId = attemptId
    this.pending = null
    this.actionError = ''
  }
}
