import type { ReactNode } from 'react'
import Header from '../components/header'
import type { AuthUser, ChallengeSummary } from '../entities/types'
import AccountDetails from '../profile/components/accountDetails'
import AvatarPicker from '../profile/components/avatarPicker'
import ProfileHeader from '../profile/components/profileHeader'
import ProfileProgress from '../profile/components/profileProgress'
import type { AvatarCatalogViewModel } from '../viewModels/avatarViewModel'
import { useProfileFlow } from './useProfileFlow'

interface ProfilePageProps {
  user: AuthUser
  streak: number
  summaries: ChallengeSummary[]
  avatarCatalog: AvatarCatalogViewModel
  onRetryAvatarCatalog: () => void
  onAvatarUpdated: (avatar: string) => void
  onUnauthorized: () => void
  onLoggedOut: () => void
  onHome: () => void
  onChallenge?: () => void
  onChallenges: () => void
  onLeaderboard?: () => void
  notice?: ReactNode
  progressVersion?: number
}

export default function ProfilePage({
  user,
  streak,
  summaries,
  avatarCatalog,
  onRetryAvatarCatalog,
  onAvatarUpdated,
  onUnauthorized,
  onLoggedOut,
  onHome,
  onChallenge,
  onChallenges,
  onLeaderboard,
  notice,
  progressVersion = 0,
}: ProfilePageProps) {
  const {
    viewModel,
    avatarPicker,
    selectAvatar,
    retry,
    logout,
    loggingOut,
    logoutError,
  } = useProfileFlow({
    user,
    summaries,
    progressVersion,
    avatarCatalog,
    onLoggedOut,
    onAvatarUpdated,
    onUnauthorized,
  })

  return (
    <div className="bg-beige min-h-screen text-black">
      <Header
        user={user}
        streak={streak}
        avatar={viewModel.avatar}
        onHome={onHome}
        onChallenge={onChallenge}
        onChallenges={onChallenges}
        onLeaderboard={onLeaderboard}
      />
      <main className="mx-auto max-w-3xl px-5 py-10 sm:py-14">
        {notice}
        <ProfileHeader
          loggingOut={loggingOut}
          logoutError={logoutError}
          onLogout={logout}
        />
        <AccountDetails
          username={viewModel.username}
          email={viewModel.email}
          avatar={viewModel.avatar}
        />
        <AvatarPicker
          viewModel={avatarPicker}
          onSelect={selectAvatar}
          onRetryCatalog={onRetryAvatarCatalog}
        />
        <ProfileProgress viewModel={viewModel} onRetry={retry} />
        <button
          type="button"
          onClick={onHome}
          className="bg-orange focus-visible:outline-green-dark mt-7 rounded-xl px-5 py-3 text-base font-bold text-white transition hover:brightness-95 focus-visible:outline-2 focus-visible:outline-offset-2 active:scale-[0.98]"
        >
          Back to recordings
        </button>
      </main>
    </div>
  )
}
