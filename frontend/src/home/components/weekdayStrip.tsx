// Hard-coded week for the streak demo.
// stalks = extra-practice challenges done that day (0–5); null = not reached yet.
const WEEK: { day: string; stalks: number | null }[] = [
  { day: 'Mon', stalks: 3 },
  { day: 'Tue', stalks: 0 },
  { day: 'Wed', stalks: 5 },
  { day: 'Thu', stalks: 1 },
  { day: 'Fri', stalks: null },
]

// [x, top, width] for each stalk, in an 80×80 drawing space.
// Index = number of stalks. 0 reuses the single-stalk layout, drawn in grey.
type Stalk = [x: number, top: number, width: number]

const LAYOUTS: Stalk[][] = [
  [[31, 14, 18]],
  [[31, 14, 18]],
  [
    [22.5, 20, 15],
    [42.5, 12, 15],
  ],
  [
    [16.5, 24, 13],
    [33.5, 12, 13],
    [50.5, 18, 13],
  ],
  [
    [12.75, 30, 11],
    [27.25, 18, 11],
    [41.75, 12, 11],
    [56.25, 22, 11],
  ],
  [
    [9, 32, 10],
    [22, 20, 10],
    [35, 12, 10],
    [48, 16, 10],
    [61, 26, 10],
  ],
]

const COLOURS = {
  active: { stalk: '#639b0b', joint: '#3f6a06' },
  empty: { stalk: '#c9c7c0', joint: '#b1afa7' },
}

function jointPositions(top: number): number[] {
  const ys: number[] = []
  for (let y = top + 14; y < 76; y += 18) ys.push(y)
  return ys
}

function BambooStalks({ count }: { count: number }) {
  const layout = LAYOUTS[Math.min(Math.max(count, 0), LAYOUTS.length - 1)]
  const colour = count === 0 ? COLOURS.empty : COLOURS.active

  return (
    <svg viewBox="4 4 72 72" className="size-full" aria-hidden="true">
      {layout.map(([x, top, width]) => (
        <g key={x}>
          <rect
            x={x}
            y={top}
            width={width}
            height={90 - top}
            rx={2}
            fill={colour.stalk}
          />
          {jointPositions(top).map((y) => (
            <rect
              key={y}
              x={x}
              y={y - 1.25}
              width={width}
              height={2.5}
              fill={colour.joint}
            />
          ))}
        </g>
      ))}
    </svg>
  )
}

function circleClass(stalks: number | null): string {
  if (stalks === null) return 'bg-beige border-2 border-green-light'
  if (stalks === 0) return 'bg-[#ecebe6]'
  return 'bg-green-pale'
}

function ariaLabel(day: string, stalks: number | null): string {
  if (stalks === null) return `${day}: not reached yet`
  if (stalks === 0) return `${day}: no challenges`
  return `${day}: ${stalks} challenge${stalks === 1 ? '' : 's'}`
}

export default function WeekdayStrip() {
  return (
    <section className="grid grid-cols-5 gap-2 sm:gap-4">
      {WEEK.map(({ day, stalks }) => (
        <div key={day} className="flex flex-col items-center gap-3">
          <span className="text-xl font-extrabold uppercase sm:text-3xl">
            {day}
          </span>
          <div
            role="img"
            aria-label={ariaLabel(day, stalks)}
            className={`shadow-card aspect-square w-full overflow-hidden rounded-full ${circleClass(stalks)}`}
          >
            {stalks !== null && <BambooStalks count={stalks} />}
          </div>
        </div>
      ))}
    </section>
  )
}
