import type { CalendarEntry, CalendarMonth } from '../../entities/calendarEntry'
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

export interface HomeProgress {
  scores: Record<string, number>
  loginDays: string[]
}

export interface HomeProfileGateway {
  loadProgress(username: string, signal: AbortSignal): Promise<HomeProgress>
}

export interface LeaderboardEntry {
  userId: number
  username: string
  avatar: string
  totalScore: number
}

export interface LeaderboardGateway {
  loadLeaderboard(signal: AbortSignal): Promise<LeaderboardEntry[]>
}

export interface HomeChallengeGateway {
  browseChallenges(
    month: CalendarMonth,
    signal: AbortSignal,
  ): Promise<CalendarEntry[]>
}
