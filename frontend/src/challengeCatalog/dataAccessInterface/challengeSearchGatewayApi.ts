import { getJson } from '../../dataAccessInterface/httpClient.ts'
import type { ChallengeSummary } from '../../entities/types'
import type { ChallengeSearchGateway } from '../boundaries/dataAccessInterfaces'

function isChallengeSummary(value: unknown): value is ChallengeSummary {
  if (typeof value !== 'object' || value === null) return false
  const challenge = value as Record<string, unknown>
  return (
    typeof challenge.name === 'string' &&
    typeof challenge.slug === 'string' &&
    typeof challenge.challenge_date === 'string' &&
    /^\d{4}-\d{2}-\d{2}$/.test(challenge.challenge_date) &&
    Number.isFinite(
      new Date(`${challenge.challenge_date}T00:00:00`).getTime(),
    ) &&
    typeof challenge.category === 'string' &&
    typeof challenge.difficulty === 'number' &&
    Number.isInteger(challenge.difficulty) &&
    challenge.difficulty >= 1 &&
    challenge.difficulty <= 5
  )
}

export const challengeSearchApi: ChallengeSearchGateway = {
  async searchChallenges(filters, signal) {
    const params = new URLSearchParams()
    for (const [key, value] of Object.entries(filters)) {
      if (value.trim()) params.set(key, value.trim())
    }
    const query = params.toString()
    const data = await getJson<{ challenges?: unknown } | null>(
      `/api/challenges/${query ? `?${query}` : ''}`,
      signal,
      'Could not load challenges. Check that the Django backend is running.',
    )
    if (
      !Array.isArray(data?.challenges) ||
      !data.challenges.every(isChallengeSummary)
    ) {
      throw new Error('The challenge search returned an unexpected format.')
    }
    return data.challenges
  },
}
