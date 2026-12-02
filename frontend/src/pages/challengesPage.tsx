import type { ReactNode } from 'react'
import Header from '../components/header'
import ChallengeBrowser from '../challengeCatalog/components/challengeBrowser'
import type { AuthUser } from '../entities/types'
import { useChallengeSearchFlow } from './useChallengeSearchFlow'

interface ChallengesPageProps {
  user: AuthUser | null
  accountLoading: boolean
  onAccount: () => void
  onHome: () => void
  onChallenge?: () => void
  onChallenges: () => void
  onOpenChallenge: (slug: string) => void
  notice?: ReactNode
}

export default function ChallengesPage({
  user,
  accountLoading,
  onAccount,
  onHome,
  onChallenge,
  onChallenges,
  onOpenChallenge,
  notice,
}: ChallengesPageProps) {
  const search = useChallengeSearchFlow()

  return (
    <div className="bg-beige min-h-screen text-black">
      <Header
        user={user}
        accountLoading={accountLoading}
        onAccount={onAccount}
        onHome={onHome}
        onChallenge={onChallenge}
        onChallenges={onChallenges}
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
