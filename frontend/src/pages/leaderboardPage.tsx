import type { ReactNode } from 'react'
import Header from '../components/header'
import type { AuthUser } from '../entities/types'
import LeaderboardCard from '../home/components/leaderboardCard'
import type { AvatarCatalogViewModel } from '../viewModels/avatarViewModel'
import { toAvatarViewModel } from '../viewModels/avatarViewModel'
import { useLeaderboardFlow } from './useLeaderboardFlow'

interface LeaderboardPageProps {
  user: AuthUser | null
  streak: number
  accountLoading: boolean
  progressVersion: number
  avatarCatalog: AvatarCatalogViewModel
  onAccount: () => void
  onHome: () => void
  onChallenge?: () => void
  onChallenges: () => void
  onLeaderboard: () => void
  notice?: ReactNode
}

export default function LeaderboardPage({
  user,
  streak,
  accountLoading,
  progressVersion,
  avatarCatalog,
  onAccount,
  onHome,
  onChallenge,
  onChallenges,
  onLeaderboard,
  notice,
}: LeaderboardPageProps) {
  const leaderboard = useLeaderboardFlow(
    user?.id ?? null,
    progressVersion,
    avatarCatalog,
  )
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
        onChallenge={onChallenge}
        onChallenges={onChallenges}
        onLeaderboard={onLeaderboard}
        activePage="leaderboard"
      />
      <main className="mx-auto max-w-3xl min-w-0 px-5 py-8 sm:px-8">
        {notice}
        <LeaderboardCard
          viewModel={leaderboard.viewModel}
          variant="page"
          onRetry={leaderboard.retry}
        />
      </main>
    </div>
  )
}
