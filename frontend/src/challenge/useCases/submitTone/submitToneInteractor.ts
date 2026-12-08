import type { SessionStore } from '../sessionStore.ts'
import type {
  SubmitToneInputBoundary,
  SubmitToneInputData,
  ToneInputData,
} from './submitToneBoundaries'
import type { ChallengeOutputBoundary } from '../../boundaries/challengeOutputBoundary'
import type { AttemptGateway } from '../../boundaries/dataAccessInterfaces'

export class SubmitToneInteractor implements SubmitToneInputBoundary {
  private readonly store: SessionStore
  private readonly gateway: AttemptGateway
  private readonly output: ChallengeOutputBoundary
  private submitting = false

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
    session.changeTone(input.answer)
    this.output.present({ status: 'ready', session: session.snapshot() })
  }

  async execute(input: SubmitToneInputData): Promise<void> {
    const session = this.store.get()
    if (!session) return
    const state = session.snapshot()
    if (this.submitting || state.stage !== 'tone') return

    this.submitting = true
    session.changeTone(input.answer)
    this.output.present({
      status: 'ready',
      session: session.snapshot(),
      pending: 'tone',
    })

    try {
      const snapshot = await this.gateway.submitTone(
        state.attemptId,
        session.snapshot().tone,
        input.signal,
      )
      if (input.signal.aborted) return
      session.recordToneSuccess(snapshot)
      this.output.present({ status: 'ready', session: session.snapshot() })
    } catch (error) {
      if (input.signal.aborted) return
      this.output.present({
        status: 'ready',
        session: session.snapshot(),
        errors: {
          tone:
            error instanceof Error
              ? error.message
              : 'Tone scoring failed. Please try again.',
        },
      })
    } finally {
      this.submitting = false
    }
  }
}
