import type {
  AttemptChoice,
  AttemptSnapshot,
  AttemptStatus,
  AttemptTurn,
  ChallengeSummary,
  ResultData,
} from './types'

export interface SessionState {
  attemptId: string
  stage: AttemptStatus
  challenge: ChallengeSummary
  opening: AttemptTurn
  conversation: AttemptTurn[]
  choices: AttemptChoice[]
  tone: string
  toneCorrect: boolean | null
  toneTime: number | null
  toneSpeedCorrect: boolean | null
  toneSimilarity: number | null
  selectedChoiceId: string | null
  activeAudio: string
  nextAction: string
  actionCorrect: boolean | null
  score: number | null
  requiredAction: string | null
  completedAt: string | null
  userId: number | null
  saved: boolean
}

export function normalizeToneInput(value: string): string {
  return value.split(/\s+/).slice(0, 2).join(' ')
}

export class ChallengeSession {
  private state: SessionState

  constructor(snapshot: AttemptSnapshot) {
    this.state = {
      attemptId: snapshot.attemptId,
      stage: snapshot.stage,
      challenge: snapshot.challenge,
      opening: snapshot.opening,
      conversation: [...snapshot.conversation],
      choices: [...snapshot.choices],
      tone: '',
      toneCorrect: snapshot.toneCorrect,
      toneTime: snapshot.toneTime,
      toneSpeedCorrect: snapshot.toneSpeedCorrect,
      toneSimilarity: snapshot.toneSimilarity,
      selectedChoiceId: null,
      activeAudio: '',
      nextAction: '',
      actionCorrect: snapshot.actionCorrect,
      score: snapshot.score,
      requiredAction: snapshot.requiredAction,
      completedAt: snapshot.completedAt,
      userId: snapshot.userId ?? null,
      saved: snapshot.saved ?? false,
    }
  }

  snapshot(): SessionState {
    return {
      ...this.state,
      conversation: [...this.state.conversation],
      choices: [...this.state.choices],
    }
  }

  changeTone(value: string): void {
    this.state.tone = normalizeToneInput(value)
  }

  recordToneSuccess(snapshot: AttemptSnapshot): void {
    this.applySnapshot(snapshot)
  }

  selectChoice(choiceId: string): void {
    const choice = this.state.choices.find((item) => item.choiceId === choiceId)
    if (!choice) {
      throw new Error('Choose a response from the current conversation turn.')
    }
    this.state.selectedChoiceId = choiceId
  }

  recordChoiceSuccess(snapshot: AttemptSnapshot): void {
    const previousLength = this.state.conversation.length
    this.applySnapshot(snapshot)
    this.state.selectedChoiceId = null
    const nextResponse = this.state.conversation
      .slice(previousLength)
      .find((turn) => turn.type === 'response')
    this.state.activeAudio = nextResponse?.transcriptUrl ?? ''
  }

  recordContinueSuccess(snapshot: AttemptSnapshot): void {
    this.applySnapshot(snapshot)
    this.state.activeAudio = ''
  }

  advanceAudio(transcriptUrl: string): void {
    const index = this.state.conversation.findIndex(
      (turn) => turn.transcriptUrl === transcriptUrl,
    )
    if (index === -1) return
    this.state.activeAudio =
      this.state.conversation[index + 1]?.transcriptUrl ?? ''
  }

  changeAction(value: string): void {
    this.state.nextAction = value
  }

  recordActionResult(snapshot: AttemptSnapshot): void {
    this.applySnapshot(snapshot)
    this.state.activeAudio = ''
  }

  buildResult(): ResultData {
    const {
      attemptId,
      challenge,
      completedAt,
      toneCorrect,
      toneTime,
      toneSpeedCorrect,
      toneSimilarity,
      actionCorrect,
      score,
      requiredAction,
      userId,
      saved,
    } = this.state
    if (
      this.state.stage !== 'completed' ||
      completedAt === null ||
      toneCorrect === null ||
      toneTime === null ||
      toneSpeedCorrect === null ||
      actionCorrect === null ||
      score === null ||
      requiredAction === null
    ) {
      throw new Error('The attempt is not complete.')
    }
    return {
      attemptId,
      challenge,
      completedAt,
      toneCorrect,
      toneTime,
      toneSpeedCorrect,
      toneSimilarity,
      actionCorrect,
      score,
      requiredAction,
      userId,
      saved,
    }
  }

  private applySnapshot(snapshot: AttemptSnapshot): void {
    const selectedChoiceId = this.state.selectedChoiceId
    this.state = {
      ...this.state,
      attemptId: snapshot.attemptId,
      stage: snapshot.stage,
      challenge: snapshot.challenge,
      opening: snapshot.opening,
      conversation: [...snapshot.conversation],
      choices: [...snapshot.choices],
      toneCorrect: snapshot.toneCorrect,
      toneTime: snapshot.toneTime,
      toneSpeedCorrect: snapshot.toneSpeedCorrect,
      toneSimilarity: snapshot.toneSimilarity,
      selectedChoiceId: snapshot.choices.some(
        (choice) => choice.choiceId === selectedChoiceId,
      )
        ? selectedChoiceId
        : null,
      actionCorrect: snapshot.actionCorrect,
      score: snapshot.score,
      requiredAction: snapshot.requiredAction,
      completedAt: snapshot.completedAt,
      userId: snapshot.userId ?? null,
      saved: snapshot.saved ?? false,
    }
  }
}
