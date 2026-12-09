import Avatar from '../../components/avatar'
import type { LeaderboardViewModel } from '../viewModels/homeViewModel'

function LeaderboardRow({
  rank,
  name,
  avatar,
  points,
  isYou,
}: LeaderboardViewModel['entries'][number]) {
  return (
    <li
      className={`hover:shadow-card flex items-center gap-4 rounded-xl bg-(--row-color) px-3 py-2.5 shadow-sm transition hover:-translate-y-0.5 ${isYou ? '[--row-color:var(--color-orange-light)]' : '[--row-color:color-mix(in_srgb,var(--color-green-pale)_60%,var(--color-beige))]'}`}
    >
      <span className="flex min-w-0 flex-1 items-center gap-2">
        <span
          className={`z-10 -mr-4 min-w-[2ch] shrink-0 text-right text-4xl leading-none font-bold tabular-nums [-webkit-text-stroke:4px_var(--row-color)] [paint-order:stroke_fill] ${isYou ? 'text-orange-dark' : 'text-green-rank'}`}
        >
          {rank}
        </span>
        <Avatar avatar={avatar} decorative className="size-12 rounded-full" />
        <span className="min-w-0 text-xl font-bold wrap-anywhere">
          {name}
          {isYou && <span className="sr-only"> (you)</span>}
        </span>
      </span>
      <span className="shrink-0 text-xl font-semibold">{points}pts</span>
    </li>
  )
}

interface LeaderboardCardProps {
  viewModel: LeaderboardViewModel
  variant?: 'card' | 'page'
  onRetry?: () => void
}

export default function LeaderboardCard({
  viewModel,
  variant = 'card',
  onRetry,
}: LeaderboardCardProps) {
  const Heading = variant === 'page' ? 'h1' : 'h2'
  return (
    <section aria-busy={viewModel.status === 'loading'}>
      <Heading className="mb-4 text-3xl font-bold">Leaderboard</Heading>
      {viewModel.status !== 'ready' ? (
        <div>
          <p
            role="status"
            className="rounded-xl bg-slate-100 px-4 py-3 text-sm text-slate-600"
          >
            {viewModel.status === 'loading'
              ? 'Loading leaderboard…'
              : viewModel.message}
          </p>
          {viewModel.status === 'error' && onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="bg-orange focus-visible:outline-green-dark mt-4 rounded-xl px-5 py-3 text-base font-bold text-white transition hover:brightness-95 focus-visible:outline-2 focus-visible:outline-offset-2 active:scale-[0.98]"
            >
              Retry leaderboard
            </button>
          )}
        </div>
      ) : viewModel.entries.length === 0 ? (
        <p role="status" className="text-base text-black/60">
          No rankings yet. Complete a challenge to get started.
        </p>
      ) : (
        <ul className="flex flex-col gap-3">
          {viewModel.entries.map((entry) => (
            <LeaderboardRow key={entry.rank} {...entry} />
          ))}
        </ul>
      )}
      {variant === 'card' && (
        <a
          href="/leaderboard"
          className="text-green-dark mt-4 inline-block text-xl font-bold"
        >
          View Full Leaderboard
        </a>
      )}
    </section>
  )
}
