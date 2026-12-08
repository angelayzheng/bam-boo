import type { ChallengeSession } from '../../../entities/challengeSession.ts'
import type { SessionStore } from '../sessionStore.ts'
import type {
  SubmitToneInputBoundary,
  SubmitToneInputData,
  ToneInputData,
} from './submitToneBoundaries'
import type {
  ChallengeOutputBoundary,
  ChallengePending,
} from '../../boundaries/challengeOutputBoundary'
import type { AttemptGateway } from '../../boundaries/dataAccessInterfaces'

export class SubmitToneInteractor implements SubmitToneInputBoundary {
  private readonly store: SessionStore
  private readonly gateway: AttemptGateway
  private readonly output: ChallengeOutputBoundary
  private submitting = false
  private pending: ChallengePending | null = null
  private toneError = ''
  private attemptId: string | null = null

  constructor(
    store: SessionStore,
    gateway: AttemptGateway,
    output: ChallengeOutputBoundary,
  ) {
    this.store = store
    this.gateway = gateway
    this.output = output
  }

  setTone(input: ToneInputData): void {
    const session = this.store.get()
    if (!session) return
    this.alignToSession(session)
    session.changeTone(input.answer)
    this.present(session)
  }

  async execute(input: SubmitToneInputData): Promise<void> {
    const session = this.store.get()
    if (!session) return
    this.alignToSession(session)
    const state = session.snapshot()
    if (this.submitting || state.stage !== 'tone') return

    this.submitting = true
    this.pending = 'tone'
    this.toneError = ''
    session.changeTone(input.answer)
    this.present(session)

    try {
      const snapshot = await this.gateway.submitTone(
        state.attemptId,
        session.snapshot().tone,
        input.signal,
      )
      if (input.signal.aborted) return
      session.recordToneSuccess(snapshot)
      this.pending = null
      this.present(session)
    } catch (error) {
      if (input.signal.aborted) return
      this.pending = null
      this.toneError =
        error instanceof Error
          ? error.message
          : 'Tone scoring failed. Please try again.'
      this.present(session)
    } finally {
      this.submitting = false
      if (this.pending === 'tone') this.pending = null
    }
  }

  private present(session: ChallengeSession): void {
    this.output.present({
      status: 'ready',
      session: session.snapshot(),
      ...(this.pending ? { pending: this.pending } : {}),
      ...(this.toneError ? { errors: { tone: this.toneError } } : {}),
    })
  }

  private alignToSession(session: ChallengeSession): void {
    const attemptId = session.snapshot().attemptId
    if (attemptId === this.attemptId) return
    this.attemptId = attemptId
    this.pending = null
    this.toneError = ''
  }
}
