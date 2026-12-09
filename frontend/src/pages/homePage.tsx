import type { ReactNode } from 'react'
import Header from '../components/header'
import type { AuthUser, ChallengeSummary } from '../entities/types'
import HomeDashboard from '../home/components/homeDashboard'
import type { AvatarCatalogViewModel } from '../viewModels/avatarViewModel'
import { toAvatarViewModel } from '../viewModels/avatarViewModel'
import { useHomeFlow } from './useHomeFlow'

interface HomePageProps {
  challenge: ChallengeSummary | null
  summaries: ChallengeSummary[]
  progressVersion: number
  streak: number
  onStart: () => void
  onChallenges: () => void
  onLeaderboard?: () => void
  onHome?: () => void
  user: AuthUser | null
  accountLoading: boolean
  avatarCatalog: AvatarCatalogViewModel
  onAccount: () => void
  onOpenChallenge: (slug: string) => void
  notice?: ReactNode
}

export default function HomePage({
  challenge,
  summaries,
  progressVersion,
  streak,
  onStart,
  onChallenges,
  onLeaderboard,
  onHome,
  user,
  accountLoading,
  avatarCatalog,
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
    avatarCatalog,
    streak,
  })
  const headerAvatar = user
    ? toAvatarViewModel(user.avatar, avatarCatalog)
    : undefined

  return (
    <div className="bg-beige grow text-black">
      <Header
        user={user}
        streak={streak}
        avatar={headerAvatar}
        accountLoading={accountLoading}
        onAccount={onAccount}
        onHome={onHome}
        onChallenge={challenge ? onStart : undefined}
        onChallenges={onChallenges}
        onLeaderboard={onLeaderboard}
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
