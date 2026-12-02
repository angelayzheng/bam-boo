import type { ReactNode } from 'react'
import Header from '../components/header'
import type { AuthUser, ChallengeSummary } from '../entities/types'
import HomeDashboard from '../home/components/homeDashboard'
import { useHomeFlow } from './useHomeFlow'

interface HomePageProps {
  challenge: ChallengeSummary | null
  summaries: ChallengeSummary[]
  progressVersion: number
  onStart: () => void
  onChallenges: () => void
  onHome?: () => void
  user: AuthUser | null
  accountLoading: boolean
  onAccount: () => void
  onOpenChallenge: (slug: string) => void
  notice?: ReactNode
}

export default function HomePage({
  challenge,
  summaries,
  progressVersion,
  onStart,
  onChallenges,
  onHome,
  user,
  accountLoading,
  onAccount,
  onOpenChallenge,
  notice,
}: HomePageProps) {
  const {
    challengeViewModel,
    calendarViewModel,
    leaderboardViewModel,
    previousMonth,
    nextMonth,
  } = useHomeFlow({
    challenge,
    summaries,
    user,
    progressVersion,
  })

  return (
    <div className="bg-beige min-h-screen text-black">
      <Header
        user={user}
        accountLoading={accountLoading}
        onAccount={onAccount}
        onHome={onHome}
        onChallenge={challenge ? onStart : undefined}
        onChallenges={onChallenges}
      />
      <HomeDashboard
        notice={notice}
        challenge={challengeViewModel}
        calendar={calendarViewModel}
        leaderboard={leaderboardViewModel}
        onStart={onStart}
        onSelectChallenge={onOpenChallenge}
        onPreviousMonth={previousMonth}
        onNextMonth={nextMonth}
      />
    </div>
  )
}
