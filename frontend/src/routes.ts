const challengePattern = /^\/challenges\/([^/]+?)(\/complete)?\/?$/

export interface ChallengeRoute {
  slug: string
  results: boolean
}

export function parseChallengePath(pathname: string): ChallengeRoute | null {
  const match = challengePattern.exec(pathname)
  if (!match) return null
  try {
    return { slug: decodeURIComponent(match[1]), results: Boolean(match[2]) }
  } catch {
    return null
  }
}

export const challengePath = (slug: string) =>
  `/challenges/${encodeURIComponent(slug)}`
export const resultsPath = (slug: string) => `${challengePath(slug)}/complete`

export type Route =
  | 'home'
  | 'challenges'
  | 'leaderboard'
  | 'challenge'
  | 'results'
  | 'login'
  | 'signup'
  | 'profile'

export function getRoute(pathname: string): Route {
  if (pathname === '/leaderboard' || pathname === '/leaderboard/')
    return 'leaderboard'
  if (pathname === '/challenges' || pathname === '/challenges/')
    return 'challenges'
  if (pathname === '/login') return 'login'
  if (pathname === '/signup') return 'signup'
  if (pathname === '/profile') return 'profile'
  const challenge = parseChallengePath(pathname)
  if (!challenge) return 'home'
  return challenge.results ? 'results' : 'challenge'
}
