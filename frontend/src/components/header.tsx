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
  streak?: number
}

// Runs a navigation callback without a full page reload, if one is provided.
function navigate(callback?: () => void) {
  return callback
    ? (event: MouseEvent) => {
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
  streak,
}: HeaderProps) {
  return (
    <header className="bg-beige">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4 sm:px-8">
        <div className="flex items-center gap-8">
          <a
            href="/"
            onClick={navigate(onHome)}
            className="focus-visible:outline-green-dark rounded-lg transition hover:opacity-80 focus-visible:outline-2 focus-visible:outline-offset-4"
            aria-label="bam-boo home"
          >
            <img src={logo} alt="Bam-boo!" className="h-9 w-auto" />
          </a>
          {!compact && (
            <nav className="hidden items-center gap-4 text-lg font-bold text-black sm:flex">
              <a
                href="/"
                onClick={navigate(onChallenge ?? onHome)}
                className={navLink}
              >
                Today’s Challenge
              </a>
              <a href="/leaderboard" className={navLink}>
                Leaderboard
              </a>
            </nav>
          )}
        </div>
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
