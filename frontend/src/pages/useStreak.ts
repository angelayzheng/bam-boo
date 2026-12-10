import { useEffect, useMemo, useState } from 'react'
import type { AuthUser } from '../entities/types'
import { calendarToday } from '../entities/calendarEntry'
import { profileApi } from '../home/dataAccessInterface/profileGatewayApi'
import type { LoadStreakInputBoundary } from '../home/useCases/loadStreak/loadStreakBoundaries'
import { LoadStreakInteractor } from '../home/useCases/loadStreak/loadStreakInteractor'
import type { StreakViewModel } from '../home/useCases/loadStreak/loadStreakPresenter'
import { LoadStreakPresenter } from '../home/useCases/loadStreak/loadStreakPresenter'

export function useStreak(
  user: AuthUser | null,
  progressVersion: number,
): StreakViewModel {
  const username = user?.username ?? null
  const [viewModel, setViewModel] = useState<StreakViewModel>({
    username: null,
    value: 0,
    challengeDayCounts: null,
  })

  const loadStreak = useMemo<LoadStreakInputBoundary>(
    () =>
      new LoadStreakInteractor(
        profileApi,
        new LoadStreakPresenter(setViewModel),
      ),
    [],
  )

  useEffect(() => {
    if (!username) return
    const controller = new AbortController()
    void loadStreak.execute({
      username,
      today: calendarToday(),
      signal: controller.signal,
    })
    return () => controller.abort()
  }, [loadStreak, username, progressVersion])

  // A streak loaded for someone else, or before logging out, never shows.
  return viewModel.username === username
    ? viewModel
    : { username, value: 0, challengeDayCounts: null }
}
