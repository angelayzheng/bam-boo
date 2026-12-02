import type { ChallengeSummary } from '../../../entities/types'
import type { ChallengeSearchFilters } from '../../boundaries/dataAccessInterfaces'

export interface SearchChallengesInputData {
  filters: ChallengeSearchFilters
  signal: AbortSignal
}

export type SearchChallengesOutputData =
  | { status: 'loading' }
  | { status: 'ready'; challenges: ChallengeSummary[] }
  | { status: 'error'; message: string }

export interface SearchChallengesInputBoundary {
  execute(input: SearchChallengesInputData): Promise<void>
}

export interface SearchChallengesOutputBoundary {
  present(output: SearchChallengesOutputData): void
}
