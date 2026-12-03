import type { MouseEvent } from 'react'
import { FlameIcon } from './icons'
import Avatar from './avatar'
import logo from '../assets/bamboo-logo-inline.svg'
import type { AuthUser } from '../entities/types'
import type { AvatarViewModel } from '../viewModels/avatarViewModel'

interface HeaderProps {
  compact?: boolean
  user?: AuthUser | null
  avatar?: AvatarViewModel
  accountLoading?: boolean
  onAccount?: () => void
  onHome?: () => void
  onChallenge?: () => void
  onChallenges?: () => void
  onLeaderboard?: () => void
  activePage?: 'challenges' | 'leaderboard'
  streak?: number
}

// Runs a navigation callback without a full page reload, if one is provided.
function navigate(callback?: () => void) {
  return callback
    ? (event: MouseEvent) => {
        if (
          event.defaultPrevented ||
          event.button !== 0 ||
          event.metaKey ||
          event.ctrlKey ||
          event.shiftKey ||
          event.altKey
        )
          return
        event.preventDefault()
        callback()
      }
    : undefined
}

const navLink =
  'rounded-lg px-2 py-1 transition hover:bg-green-pale/60 hover:text-green-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-green-dark'

export default function Header({
  compact = false,
  user,
  avatar,
  accountLoading = false,
  onAccount,
  onHome,
  onChallenge,
  onChallenges,
  onLeaderboard,
  activePage,
  streak,
}: HeaderProps) {
  return (
    <header className="bg-beige">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-4 gap-y-3 px-5 py-4 sm:px-8">
        <a
          href="/"
          onClick={navigate(onHome)}
          className="focus-visible:outline-green-dark rounded-lg transition hover:opacity-80 focus-visible:outline-2 focus-visible:outline-offset-4"
          aria-label="bam-boo home"
        >
          <img src={logo} alt="Bam-boo!" className="h-7 w-auto sm:h-9" />
        </a>
        {!compact && (
          <nav
            aria-label="Main navigation"
            className="order-last flex w-full flex-wrap items-center gap-2 text-base font-bold text-black sm:order-none sm:ml-4 sm:w-auto sm:flex-1 sm:text-lg"
          >
            <a
              href="/"
              onClick={navigate(onChallenge ?? onHome)}
              className={navLink}
            >
              Today’s Challenge
            </a>
            <a
              href="/challenges"
              onClick={navigate(onChallenges)}
              className={navLink}
              aria-current={activePage === 'challenges' ? 'page' : undefined}
            >
              All Challenges
            </a>
            <a
              href="/leaderboard"
              onClick={navigate(onLeaderboard)}
              className={navLink}
              aria-current={activePage === 'leaderboard' ? 'page' : undefined}
            >
              Leaderboard
            </a>
          </nav>
        )}
        {compact ? (
          user &&
          avatar && (
            <a
              href="/profile"
              onClick={navigate(onAccount)}
              aria-label={`${user.username} profile`}
              className="focus-visible:outline-green-dark rounded-full transition hover:opacity-80 focus-visible:outline-2 focus-visible:outline-offset-4"
            >
              <Avatar
                avatar={avatar}
                className="size-9 rounded-full"
                decorative
              />
            </a>
          )
        ) : accountLoading ? (
          <span role="status" className="text-base text-black/60">
            Checking account…
          </span>
        ) : (
          <div className="flex items-center gap-4 sm:gap-5">
            {user && (
              <div className="text-orange flex items-center gap-1 text-lg font-bold">
                <FlameIcon className="size-5" />
                <span>{streak ?? 0}</span>
              </div>
            )}
            <a
              href={user ? '/profile' : '/login'}
              onClick={navigate(onAccount)}
              className="focus-visible:outline-green-dark hover:bg-green-pale/50 flex min-w-0 items-center gap-2 rounded-xl px-2 py-1 text-lg font-bold text-black transition focus-visible:outline-2 focus-visible:outline-offset-2"
            >
              {user && avatar && (
                <Avatar
                  avatar={avatar}
                  className="size-8 rounded-full"
                  decorative
                />
              )}
              <span className="max-w-36 truncate">
                {user ? user.username : 'Log in'}
              </span>
            </a>
          </div>
        )}
      </div>
    </header>
  )
}
