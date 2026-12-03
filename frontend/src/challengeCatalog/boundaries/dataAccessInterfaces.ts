import type { ChallengeSummary } from '../../entities/types'

export interface ChallengeSearchFilters {
  name: string
  category: string
  date: string
  difficulty: string
}

export interface ChallengeSearchGateway {
  searchChallenges(
    filters: ChallengeSearchFilters,
    signal: AbortSignal,
  ): Promise<ChallengeSummary[]>
}
