import five from '../../assets/streak/five.svg'
import four from '../../assets/streak/four.svg'
import missed from '../../assets/streak/missed.svg'
import one from '../../assets/streak/one.svg'
import three from '../../assets/streak/three.svg'
import two from '../../assets/streak/two.svg'
import type { WeekdayStreakDay } from '../viewModels/homeViewModel'

const STREAK_ASSETS = [missed, one, two, three, four, five]

interface WeekdayStripProps {
  days: WeekdayStreakDay[]
}

function ariaLabel({ day, count }: WeekdayStreakDay): string {
  if (count === null) return `${day}: not reached yet`
  if (count === 0) return `${day}: no completed challenges`
  return `${day}: ${count} completed challenge${count === 1 ? '' : 's'}`
}

export default function WeekdayStrip({ days }: WeekdayStripProps) {
  return (
    <section
      aria-label="Challenges completed this week"
      className="grid grid-cols-5 gap-2 sm:gap-4"
    >
      {days.map((entry) => (
        <div
          key={entry.date}
          className="flex flex-col items-center gap-3"
          aria-label={ariaLabel(entry)}
        >
          <span className="text-xl font-extrabold uppercase sm:text-3xl">
            {entry.day}
          </span>
          {entry.count === null ? (
            <div
              role="img"
              aria-label={ariaLabel(entry)}
              className="shadow-card border-green-light bg-beige aspect-square w-full rounded-full border-2"
            />
          ) : (
            <img
              src={STREAK_ASSETS[Math.min(Math.max(entry.count, 0), 5)]}
              alt=""
              role="img"
              aria-label={ariaLabel(entry)}
              className="shadow-card aspect-square w-full rounded-full"
            />
          )}
        </div>
      ))}
    </section>
  )
}
