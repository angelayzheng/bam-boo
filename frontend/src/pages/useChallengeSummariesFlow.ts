import { useCallback, useEffect, useMemo, useState } from 'react'
import type { ChallengeSummary } from '../entities/types'
import { loadChallengeSummaries } from '../challenge/dataAccessInterface/challengeGatewayApi'
import type { LoadTodayChallengeInputBoundary } from '../home/useCases/loadTodayChallenge/loadTodayChallengeBoundaries'
import { LoadTodayChallengeInteractor } from '../home/useCases/loadTodayChallenge/loadTodayChallengeInteractor'

/**
 * Composition root for the app shell's challenge summaries.
 *
 * Loads the public summaries once (and on retry), then lets the
 * loadTodayChallenge use case decide which challenge the shell treats as today's.
 */
export function useChallengeSummariesFlow(): {
  summaries: ChallengeSummary[]
  todayChallenge: ChallengeSummary | null
  error: string
  retry: () => void
} {
  const [summaries, setSummaries] = useState<ChallengeSummary[]>([])
  const [todayChallenge, setTodayChallenge] = useState<ChallengeSummary | null>(
    null,
  )
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)

  const loadToday = useMemo<LoadTodayChallengeInputBoundary>(
    () =>
      new LoadTodayChallengeInteractor({
        present: ({ challenge }) => setTodayChallenge(challenge),
      }),
    [],
  )

  useEffect(() => {
    const controller = new AbortController()
    loadChallengeSummaries(controller.signal)
      .then((loaded) => {
        if (controller.signal.aborted) return
        setSummaries(loaded)
        loadToday.execute({ summaries: loaded })
      })
      .catch((cause: unknown) => {
        if (!controller.signal.aborted) {
          setError(
            cause instanceof Error
              ? cause.message
              : 'Could not load the recording.',
          )
        }
      })
    return () => controller.abort()
  }, [loadToday, attempt])

  const retry = useCallback(() => {
    setError('')
    setAttempt((value) => value + 1)
  }, [])

  return { summaries, todayChallenge, error, retry }
}
