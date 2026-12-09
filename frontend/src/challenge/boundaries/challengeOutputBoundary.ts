import type { ChallengeSummary, ResultData } from '../../entities/types'
import type { SessionState } from '../../entities/challengeSession'

export type ChallengePending = 'tone' | 'choice' | 'continue' | 'action'

export interface ChallengeErrors {
  tone?: string
  choice?: string
  continue?: string
  action?: string
}

export type ChallengeOutputData =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'unimplemented'; challenge: ChallengeSummary }
  | {
      status: 'ready'
      session: SessionState
      pending?: ChallengePending
      errors?: ChallengeErrors
    }
  | {
      status: 'complete'
      session: SessionState
      result: ResultData
    }

export interface ChallengeOutputBoundary {
  present(output: ChallengeOutputData): void
}
