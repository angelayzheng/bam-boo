import type { ChallengeSearchFilters } from '../boundaries/dataAccessInterfaces'
import {
  challengeCategoryOptions,
  type ChallengeSearchViewModel,
} from '../viewModels/challengeSearchViewModel'

interface ChallengeBrowserProps {
  filters: ChallengeSearchFilters
  viewModel: ChallengeSearchViewModel
  onChangeFilter: (key: keyof ChallengeSearchFilters, value: string) => void
  onSubmit: () => void
  onClear: () => void
  onRetry: () => void
  onOpenChallenge: (slug: string) => void
}

const inputClassName =
  'focus-visible:outline-green-dark mt-2 min-w-0 w-full rounded-xl border border-black/25 bg-white px-3 py-2.5 font-normal focus-visible:outline-2 focus-visible:outline-offset-2'
const buttonClassName =
  'focus-visible:outline-green-dark rounded-xl px-5 py-2.5 font-semibold transition hover:brightness-105 focus-visible:outline-2 focus-visible:outline-offset-2'

export default function ChallengeBrowser({
  filters,
  viewModel,
  onChangeFilter,
  onSubmit,
  onClear,
  onRetry,
  onOpenChallenge,
}: ChallengeBrowserProps) {
  return (
    <section
      aria-labelledby="browse-challenges-heading"
      className="min-w-0 border-t border-black/15 pt-8 lg:col-span-2"
    >
      <h2 id="browse-challenges-heading" className="text-3xl font-bold">
        Browse challenges
      </h2>
      <p className="mt-2 text-black/70">
        Find a recording by name or narrow your choices with filters.
      </p>
      <form
        role="search"
        aria-label="Search challenges"
        className="mt-6 grid min-w-0 gap-4 sm:grid-cols-2 lg:grid-cols-4"
        onSubmit={(event) => {
          event.preventDefault()
          onSubmit()
        }}
      >
        <label className="min-w-0 font-semibold sm:col-span-2 lg:col-span-4">
          Challenge name
          <input
            type="search"
            name="name"
            value={filters.name}
            onChange={(event) => onChangeFilter('name', event.target.value)}
            placeholder="Search by name…"
            className={inputClassName}
          />
        </label>
        <label className="min-w-0 font-semibold">
          Category
          <select
            name="category"
            value={filters.category}
            onChange={(event) => onChangeFilter('category', event.target.value)}
            className={inputClassName}
          >
            <option value="">All categories</option>
            {challengeCategoryOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </label>
        <label className="min-w-0 font-semibold">
          Difficulty
          <select
            name="difficulty"
            value={filters.difficulty}
            onChange={(event) =>
              onChangeFilter('difficulty', event.target.value)
            }
            className={inputClassName}
          >
            <option value="">All difficulties</option>
            {[1, 2, 3, 4, 5].map((difficulty) => (
              <option key={difficulty} value={difficulty}>
                {difficulty} of 5
              </option>
            ))}
          </select>
        </label>
        <label className="min-w-0 font-semibold">
          Challenge date
          <input
            type="date"
            name="date"
            min="0001-01-01"
            max="9999-12-31"
            value={filters.date}
            onChange={(event) => onChangeFilter('date', event.target.value)}
            className={inputClassName}
          />
        </label>
        <div className="flex flex-wrap items-end gap-2">
          <button
            type="submit"
            className={`${buttonClassName} bg-green-dark text-white`}
          >
            Search
          </button>
          <button
            type="button"
            onClick={onClear}
            className={`${buttonClassName} border border-black/25`}
          >
            Clear filters
          </button>
        </div>
      </form>

      <div className="mt-6" aria-busy={viewModel.status === 'loading'}>
        <p role="status" className="text-sm text-black/70">
          {viewModel.message}
        </p>
        {viewModel.status === 'error' && (
          <button
            type="button"
            onClick={onRetry}
            className="focus-visible:outline-green-dark mt-3 font-semibold underline underline-offset-4 focus-visible:outline-2"
          >
            Retry search
          </button>
        )}
        {viewModel.challenges.length > 0 && (
          <ul className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {viewModel.challenges.map((challenge) => (
              <li
                key={challenge.slug}
                className="border-orange/60 flex min-w-0 flex-col rounded-2xl border bg-white/50 p-5"
              >
                <p className="text-sm font-semibold text-black/70">
                  {challenge.categoryLabel} · {challenge.difficultyLabel}
                </p>
                <h3 className="mt-2 text-xl font-bold wrap-break-word">
                  {challenge.name}
                </h3>
                <p className="mt-2 mb-5 text-sm text-black/70">
                  {challenge.dateLabel}
                </p>
                <button
                  type="button"
                  onClick={() => onOpenChallenge(challenge.slug)}
                  aria-label={`Play ${challenge.name}`}
                  className={`${buttonClassName} bg-green-light mt-auto self-start`}
                >
                  Play challenge →
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
    </section>
  )
}
