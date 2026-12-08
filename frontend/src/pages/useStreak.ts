import { useEffect, useState } from 'react'
import type { AuthUser } from '../entities/types'
import { calendarToday } from '../entities/calendarEntry'
import { computeStreak } from '../entities/challengeStreak'
import { profileApi } from '../home/dataAccessInterface/profileGatewayApi'

export function useStreak(
  user: AuthUser | null,
  progressVersion: number,
): number {
  const username = user?.username ?? null
  const [streakState, setStreakState] = useState<{
    username: string | null
    value: number
  }>({ username: null, value: 0 })

  useEffect(() => {
    if (!username) return
    const controller = new AbortController()
    profileApi
      .loadProgress(username, controller.signal)
      .then((progress) => {
        if (controller.signal.aborted) return
        setStreakState({
          username,
          value: computeStreak(progress.challengeDays, calendarToday()),
        })
      })
      .catch(() => {
        if (!controller.signal.aborted) setStreakState({ username, value: 0 })
      })
    return () => controller.abort()
  }, [username, progressVersion])

  // A streak loaded for someone else, or before logging out, never shows.
  return streakState.username === username ? streakState.value : 0
}
