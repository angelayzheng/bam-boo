import type { SessionStore } from '../sessionStore.ts'
import type {
  AdvanceConversationInputBoundary,
  AudioEndedInputData,
  ContinueToActionInputData,
  SelectChoiceInputData,
  SendChoiceInputData,
} from './advanceConversationBoundaries'
import type { ChallengeOutputBoundary } from '../../boundaries/challengeOutputBoundary'
import type { AttemptGateway } from '../../boundaries/dataAccessInterfaces'

export class AdvanceConversationInteractor implements AdvanceConversationInputBoundary {
  private readonly store: SessionStore
  private readonly gateway: AttemptGateway
  private readonly output: ChallengeOutputBoundary
  private sendingChoice = false
  private continuing = false

  constructor(
    store: SessionStore,
    gateway: AttemptGateway,
    output: ChallengeOutputBoundary,
  ) {
    this.store = store
    this.gateway = gateway
    this.output = output
  }

  selectChoice(input: SelectChoiceInputData): void {
    const session = this.store.get()
    if (!session) return
    session.selectChoice(input.choiceId)
    this.output.present({ status: 'ready', session: session.snapshot() })
  }

  async sendChoice(input: SendChoiceInputData): Promise<void> {
    const session = this.store.get()
    if (!session) return
    const state = session.snapshot()
    if (
      this.sendingChoice ||
      state.stage !== 'conversation' ||
      state.selectedChoiceId === null
    ) {
      return
    }

    this.sendingChoice = true
    this.output.present({
      status: 'ready',
      session: session.snapshot(),
      pending: 'choice',
    })
    try {
      const snapshot = await this.gateway.chooseResponse(
        state.attemptId,
        state.selectedChoiceId,
        input.signal,
      )
      if (input.signal.aborted) return
      session.recordChoiceSuccess(snapshot)
      this.output.present({ status: 'ready', session: session.snapshot() })
    } catch (error) {
      if (input.signal.aborted) return
      this.output.present({
        status: 'ready',
        session: session.snapshot(),
        errors: {
          choice:
            error instanceof Error
              ? error.message
              : 'Could not send your response. Please try again.',
        },
      })
    } finally {
      this.sendingChoice = false
    }
  }

  async continueToAction(input: ContinueToActionInputData): Promise<void> {
    const session = this.store.get()
    if (!session) return
    const state = session.snapshot()
    if (
      this.continuing ||
      state.stage !== 'conversation' ||
      state.choices.length > 0
    ) {
      return
    }

    this.continuing = true
    this.output.present({
      status: 'ready',
      session: session.snapshot(),
      pending: 'continue',
    })
    try {
      const snapshot = await this.gateway.continueConversation(
        state.attemptId,
        input.signal,
      )
      if (input.signal.aborted) return
      session.recordContinueSuccess(snapshot)
      this.output.present({ status: 'ready', session: session.snapshot() })
    } catch (error) {
      if (input.signal.aborted) return
      this.output.present({
        status: 'ready',
        session: session.snapshot(),
        errors: {
          continue:
            error instanceof Error
              ? error.message
              : 'Could not continue the challenge. Please try again.',
        },
      })
    } finally {
      this.continuing = false
    }
  }

  audioEnded(input: AudioEndedInputData): void {
    const session = this.store.get()
    if (!session) return
    session.advanceAudio(input.transcriptUrl)
    this.output.present({ status: 'ready', session: session.snapshot() })
  }
}
