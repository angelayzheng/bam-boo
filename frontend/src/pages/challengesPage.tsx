import type { ReactNode } from 'react'
import Header from '../components/header'
import ChallengeBrowser from '../challengeCatalog/components/challengeBrowser'
import type { AuthUser } from '../entities/types'
import type { AvatarCatalogViewModel } from '../viewModels/avatarViewModel'
import { toAvatarViewModel } from '../viewModels/avatarViewModel'
import { useChallengeSearchFlow } from './useChallengeSearchFlow'

interface ChallengesPageProps {
  user: AuthUser | null
  streak: number
  accountLoading: boolean
  avatarCatalog: AvatarCatalogViewModel
  onAccount: () => void
  onHome: () => void
  onChallenge?: () => void
  onChallenges: () => void
  onLeaderboard?: () => void
  onOpenChallenge: (slug: string) => void
  notice?: ReactNode
}

export default function ChallengesPage({
  user,
  streak,
  accountLoading,
  avatarCatalog,
  onAccount,
  onHome,
  onChallenge,
  onChallenges,
  onLeaderboard,
  onOpenChallenge,
  notice,
}: ChallengesPageProps) {
  const search = useChallengeSearchFlow()
  const headerAvatar = user
    ? toAvatarViewModel(user.avatar, avatarCatalog)
    : undefined

  return (
    <div className="bg-beige min-h-screen text-black">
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
        activePage="challenges"
      />
      <main className="mx-auto max-w-7xl min-w-0 px-5 py-8 sm:px-8">
        {notice}
        <ChallengeBrowser
          filters={search.filters}
          viewModel={search.viewModel}
          onChangeFilter={search.changeFilter}
          onSubmit={search.submit}
          onClear={search.clear}
          onRetry={search.retry}
          onOpenChallenge={onOpenChallenge}
        />
      </main>
    </div>
  )
}
