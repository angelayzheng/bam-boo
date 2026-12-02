import { FlameIcon } from '../../components/icons'
import type { CalendarViewModel } from '../viewModels/homeViewModel'
import Stars from './stars'

interface CalendarGridProps {
  viewModel: CalendarViewModel
  onSelectChallenge: (slug: string) => void
  onPreviousMonth: () => void
  onNextMonth: () => void
}

export default function CalendarGrid({
  viewModel,
  onSelectChallenge,
  onPreviousMonth,
  onNextMonth,
}: CalendarGridProps) {
  return (
    <section className="min-w-0">
            <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex items-center">
            <button
              type="button"
              onClick={onPreviousMonth}
              aria-label="Previous month"
              className="hover:bg-green-pale/60 focus-visible:outline-green-dark grid size-9 cursor-pointer place-items-center rounded-lg text-3xl leading-none font-bold transition focus-visible:outline-2"
            >
              ‹
            </button>
            <button
              type="button"
              onClick={onNextMonth}
              aria-label="Next month"
              className="hover:bg-green-pale/60 focus-visible:outline-green-dark grid size-9 cursor-pointer place-items-center rounded-lg text-3xl leading-none font-bold transition focus-visible:outline-2"
            >
              ›
            </button>
          </div>
          <h2 className="text-3xl font-bold">{viewModel.monthLabel}</h2>
        </div>
        <p className="text-orange flex items-center gap-1 text-lg font-bold">
          {viewModel.streak}-day streak
          <FlameIcon className="size-5" />
        </p>
      </div>

      {viewModel.status === 'error' && (
        <p
          role="status"
          className="mb-3 rounded-xl bg-slate-100 px-4 py-3 text-sm text-slate-600"
        >
          {viewModel.message}
        </p>
      )}

      <div className="shadow-card overflow-hidden rounded-2xl">
        <div className="bg-green-dark grid grid-cols-7 py-4 text-center text-sm font-semibold text-white uppercase sm:text-lg">
          {viewModel.weekdays.map((day) => (
            <div key={day}>{day}</div>
          ))}
        </div>
        <div className="bg-green-light/60 grid grid-cols-7 gap-px">
          {viewModel.days.map((day) => {
            const slug = day.slug
            return (
              <button
                key={day.key}
                type="button"
                disabled={!day.clickable}
                onClick={
                  day.clickable && slug
                    ? () => onSelectChallenge(slug)
                    : undefined
                }
                className={`flex min-h-16 min-w-0 flex-col items-start gap-1 overflow-hidden p-1.5 text-left transition sm:min-h-24 sm:p-3 ${day.isToday ? 'bg-orange-light/30' : 'bg-beige'} ${day.clickable ? 'hover:bg-green-pale/60 focus-visible:outline-green-dark cursor-pointer focus-visible:outline-2 focus-visible:-outline-offset-2' : 'cursor-default'}`}
                aria-label={day.label}
              >
                {day.inMonth && (
                  <>
                    <span
                      className={`text-sm font-semibold sm:text-xl ${day.isToday ? 'text-orange' : day.isWeekend ? 'text-black/40' : ''}`}
                    >
                      {day.day}
                    </span>
                    {day.missed ? (
                      <span
                        className="text-orange text-sm sm:text-lg"
                        role="img"
                        aria-label="Missed"
                      >
                        ☹
                      </span>
                    ) : (
                      day.score !== null && <Stars value={day.score} />
                    )}
                  </>
                )}
              </button>
            )
          })}
        </div>
      </div>
    </section>
  )
}
