import { useEffect, useMemo, useState } from 'react'
import { leaderboardApi } from '../home/dataAccessInterface/leaderboardGatewayApi'
import type { LoadLeaderboardInputBoundary } from '../home/useCases/loadLeaderboard/loadLeaderboardBoundaries'
import { LoadLeaderboardInteractor } from '../home/useCases/loadLeaderboard/loadLeaderboardInteractor'
import { LoadLeaderboardPresenter } from '../home/useCases/loadLeaderboard/loadLeaderboardPresenter'
import {
  initialLeaderboardViewModel,
  resolveLeaderboardAvatars,
} from '../home/viewModels/homeViewModel'
import type { AvatarCatalogViewModel } from '../viewModels/avatarViewModel'

export function useLeaderboardFlow(
  currentUserId: number | null,
  progressVersion: number,
  avatarCatalog: AvatarCatalogViewModel,
) {
  const [viewModel, setViewModel] = useState(initialLeaderboardViewModel)
  const [attempt, setAttempt] = useState(0)
  const loadLeaderboard = useMemo<LoadLeaderboardInputBoundary>(
    () =>
      new LoadLeaderboardInteractor(
        leaderboardApi,
        new LoadLeaderboardPresenter(setViewModel),
      ),
    [],
  )

  useEffect(() => {
    const controller = new AbortController()
    void loadLeaderboard.execute({ currentUserId, signal: controller.signal })
    return () => controller.abort()
  }, [loadLeaderboard, currentUserId, progressVersion, attempt])

  return {
    viewModel: resolveLeaderboardAvatars(viewModel, avatarCatalog),
    retry: () => {
      setViewModel(initialLeaderboardViewModel())
      setAttempt((value) => value + 1)
    },
  }
}
