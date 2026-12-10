import { useEffect, useMemo, useState } from 'react'
import type { AuthUser } from '../entities/types'
import type { ChallengeSummary } from '../entities/types'
import { resolveCalendarMonth, shiftMonth } from '../entities/calendarEntry'
import type { CalendarMonth } from '../entities/calendarEntry'
import type { AvatarCatalogViewModel } from '../viewModels/avatarViewModel'
import { challengeApi } from '../home/dataAccessInterface/challengeApi'
import type {
  CalendarViewModel,
  HomeChallengeViewModel,
  LeaderboardViewModel,
} from '../home/viewModels/homeViewModel'
import {
  homeReferenceDate,
  initialCalendarViewModel,
  toCalendarViewModelFromEntries,
  toHomeChallengeViewModel,
  toWeekdayStreakViewModel,
} from '../home/viewModels/homeViewModel'
import type { BrowseChallengesInputBoundary } from '../home/useCases/browseChallenges/browseChallengesBoundaries'
import { BrowseChallengesInteractor } from '../home/useCases/browseChallenges/browseChallengesInteractor'
import type { BrowseResult } from '../home/useCases/browseChallenges/browseChallengesPresenter'
import { BrowseChallengesPresenter } from '../home/useCases/browseChallenges/browseChallengesPresenter'
import { useLeaderboardFlow } from './useLeaderboardFlow'
import type { LoadTodayChallengeInputBoundary } from '../home/useCases/loadTodayChallenge/loadTodayChallengeBoundaries'
import { LoadTodayChallengeInteractor } from '../home/useCases/loadTodayChallenge/loadTodayChallengeInteractor'
import { LoadTodayChallengePresenter } from '../home/useCases/loadTodayChallenge/loadTodayChallengePresenter'

interface HomeUseCasePorts {
  today: LoadTodayChallengeInputBoundary
  browse: BrowseChallengesInputBoundary
}

interface UseHomeFlowArgs {
  challenge: ChallengeSummary | null
  summaries: ChallengeSummary[]
  user: AuthUser | null
  accountLoading: boolean
  progressVersion: number
  avatarCatalog: AvatarCatalogViewModel
  streak: number
  challengeDayCounts: Record<string, number> | null
}

export function useHomeFlow({
  challenge,
  summaries,
  user,
  accountLoading,
  progressVersion,
  avatarCatalog,
  streak,
  challengeDayCounts,
}: UseHomeFlowArgs): {
  challengeViewModel: HomeChallengeViewModel
  calendarViewModel: CalendarViewModel
  leaderboardViewModel: LeaderboardViewModel
  weekdayStreakViewModel: ReturnType<typeof toWeekdayStreakViewModel>
  previousMonth: () => void
  nextMonth: () => void
} {
  const referenceDate = homeReferenceDate(challenge)
  const weekdayCounts = !accountLoading && !user ? {} : challengeDayCounts
  const weekdayStreakViewModel = toWeekdayStreakViewModel(
    weekdayCounts,
    referenceDate,
  )
  const [challengeViewModel, setChallengeViewModel] = useState(() =>
    toHomeChallengeViewModel(challenge),
  )
  const [chosenMonth, setChosenMonth] = useState<CalendarMonth | null>(null)
  const month = useMemo(
    () => resolveCalendarMonth(referenceDate, chosenMonth),
    [referenceDate, chosenMonth],
  )
  const [browseResult, setBrowseResult] = useState<BrowseResult | null>(null)
  const { viewModel: leaderboardViewModel } = useLeaderboardFlow(
    user?.id ?? null,
    progressVersion,
    avatarCatalog,
  )

  const calendarViewModel = useMemo(
    () =>
      browseResult === null
        ? initialCalendarViewModel(referenceDate)
        : toCalendarViewModelFromEntries(
            browseResult.month,
            browseResult.entries,
            streak,
            browseResult.error ? 'error' : 'ready',
            browseResult.error,
          ),
    [browseResult, streak, referenceDate],
  )

  const useCases = useMemo<HomeUseCasePorts>(() => {
    const today: LoadTodayChallengeInputBoundary =
      new LoadTodayChallengeInteractor(
        new LoadTodayChallengePresenter(setChallengeViewModel),
      )
    const browse: BrowseChallengesInputBoundary =
      new BrowseChallengesInteractor(
        challengeApi,
        new BrowseChallengesPresenter(setBrowseResult),
      )
    return { today, browse }
  }, [])

  useEffect(() => {
    if (summaries.length === 0) return
    useCases.today.execute({ summaries })
  }, [useCases, summaries])

  useEffect(() => {
    const controller = new AbortController()
    void useCases.browse.execute({ month, signal: controller.signal })
    return () => controller.abort()
  }, [useCases, month, user?.username, progressVersion])

  return {
    challengeViewModel,
    calendarViewModel,
    leaderboardViewModel,
    weekdayStreakViewModel,
    previousMonth: () => setChosenMonth(shiftMonth(month, -1)),
    nextMonth: () => setChosenMonth(shiftMonth(month, 1)),
  }
}
