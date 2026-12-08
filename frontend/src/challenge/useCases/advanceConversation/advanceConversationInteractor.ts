import type { ChallengeSession } from '../../../entities/challengeSession.ts'
import type { SessionStore } from '../sessionStore.ts'
import type {
  AdvanceConversationInputBoundary,
  AudioEndedInputData,
  ContinueToActionInputData,
  SelectChoiceInputData,
  SendChoiceInputData,
} from './advanceConversationBoundaries'
import type {
  ChallengeErrors,
  ChallengeOutputBoundary,
  ChallengePending,
} from '../../boundaries/challengeOutputBoundary'
import type { AttemptGateway } from '../../boundaries/dataAccessInterfaces'

export class AdvanceConversationInteractor implements AdvanceConversationInputBoundary {
  private readonly store: SessionStore
  private readonly gateway: AttemptGateway
  private readonly output: ChallengeOutputBoundary
  private sendingChoice = false
  private continuing = false
  private pending: ChallengePending | null = null
  private choiceError = ''
  private continueError = ''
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

  selectChoice(input: SelectChoiceInputData): void {
    const session = this.store.get()
    if (!session) return
    this.alignToSession(session)
    session.selectChoice(input.choiceId)
    this.choiceError = ''
    this.present(session)
  }

  async sendChoice(input: SendChoiceInputData): Promise<void> {
    const session = this.store.get()
    if (!session) return
    this.alignToSession(session)
    const state = session.snapshot()
    if (
      this.sendingChoice ||
      state.stage !== 'conversation' ||
      state.selectedChoiceId === null
    ) {
      return
    }

    this.sendingChoice = true
    this.pending = 'choice'
    this.choiceError = ''
    this.present(session)
    try {
      const snapshot = await this.gateway.chooseResponse(
        state.attemptId,
        state.selectedChoiceId,
        input.signal,
      )
      if (input.signal.aborted) return
      session.recordChoiceSuccess(snapshot)
      this.pending = null
      this.present(session)
    } catch (error) {
      if (input.signal.aborted) return
      this.pending = null
      this.choiceError =
        error instanceof Error
          ? error.message
          : 'Could not send your response. Please try again.'
      this.present(session)
    } finally {
      this.sendingChoice = false
      if (this.pending === 'choice') this.pending = null
    }
  }

  async continueToAction(input: ContinueToActionInputData): Promise<void> {
    const session = this.store.get()
    if (!session) return
    this.alignToSession(session)
    const state = session.snapshot()
    if (
      this.continuing ||
      state.stage !== 'conversation' ||
      state.choices.length > 0
    ) {
      return
    }

    this.continuing = true
    this.pending = 'continue'
    this.continueError = ''
    this.present(session)
    try {
      const snapshot = await this.gateway.continueConversation(
        state.attemptId,
        input.signal,
      )
      if (input.signal.aborted) return
      session.recordContinueSuccess(snapshot)
      this.pending = null
      this.present(session)
    } catch (error) {
      if (input.signal.aborted) return
      this.pending = null
      this.continueError =
        error instanceof Error
          ? error.message
          : 'Could not continue the challenge. Please try again.'
      this.present(session)
    } finally {
      this.continuing = false
      if (this.pending === 'continue') this.pending = null
    }
  }

  audioEnded(input: AudioEndedInputData): void {
    const session = this.store.get()
    if (!session) return
    this.alignToSession(session)
    session.advanceAudio(input.transcriptUrl)
    this.present(session)
  }

  private present(session: ChallengeSession): void {
    const errors: ChallengeErrors = {}
    if (this.choiceError) errors.choice = this.choiceError
    if (this.continueError) errors.continue = this.continueError
    this.output.present({
      status: 'ready',
      session: session.snapshot(),
      ...(this.pending ? { pending: this.pending } : {}),
      ...(Object.keys(errors).length > 0 ? { errors } : {}),
    })
  }

  private alignToSession(session: ChallengeSession): void {
    const attemptId = session.snapshot().attemptId
    if (attemptId === this.attemptId) return
    this.attemptId = attemptId
    this.pending = null
    this.choiceError = ''
    this.continueError = ''
  }
}
