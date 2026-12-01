import type { ReactNode } from 'react'
import Header from '../components/header'
import type { AuthUser, ChallengeSummary } from '../entities/types'
import HomeDashboard from '../home/components/homeDashboard'
import { useHomeFlow } from './useHomeFlow'
import { useChallengeSearchFlow } from './useChallengeSearchFlow'
import ChallengeBrowser from '../home/components/challengeBrowser'

interface HomePageProps {
  challenge: ChallengeSummary | null
  summaries: ChallengeSummary[]
  progressVersion: number
  onStart: () => void
  onOpenChallenge: (slug: string) => void
  onHome?: () => void
  user: AuthUser | null
  accountLoading: boolean
  onAccount: () => void
  notice?: ReactNode
}

export default function HomePage({
  challenge,
  summaries,
  progressVersion,
  onStart,
  onOpenChallenge,
  onHome,
  user,
  accountLoading,
  onAccount,
  notice,
}: HomePageProps) {
  const search = useChallengeSearchFlow()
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
      />
      <HomeDashboard
        notice={notice}
        challenge={challengeViewModel}
        calendar={calendarViewModel}
        leaderboard={leaderboardViewModel}
        onStart={onStart}
        onPreviousMonth={previousMonth}
        onNextMonth={nextMonth}
      >
        <ChallengeBrowser
          filters={search.filters}
          viewModel={search.viewModel}
          onChangeFilter={search.changeFilter}
          onSubmit={search.submit}
          onClear={search.clear}
          onRetry={search.retry}
          onOpenChallenge={onOpenChallenge}
        />
      </HomeDashboard>
    </div>
  )
}
