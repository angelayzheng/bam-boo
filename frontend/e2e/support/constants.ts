import e2eDate from './e2e-date.json' with { type: 'json' }

export const PASSWORD = 'E2ePassword!23'

export const USERS = {
  admin: 'e2e-admin',
  player: 'e2e-player',
  completed: 'e2e-completed',
  gap: 'e2e-gap',
  avatar: 'e2e-avatar',
  signed: 'e2e-signed',
  other: 'e2e-other',
  inactive: 'e2e-inactive',
} as const

export const CHALLENGES = {
  forgot: 'forgot-password-x3',
  charged: 'charged-twice',
  placeholder: 'placeholder-challenge',
} as const

export const E2E_TODAY = e2eDate.today
// Midday UTC that remains on the same America/Toronto date in EST or EDT.
export const FIXED_NOW = new Date(`${E2E_TODAY}T17:00:00.000Z`)

const monthFormatter = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'UTC',
  month: 'long',
  year: 'numeric',
})

const todayFormatter = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Toronto',
  weekday: 'long',
  month: 'long',
  day: 'numeric',
  year: 'numeric',
})

function monthLabel(offset: number): string {
  const [year, month] = E2E_TODAY.split('-').map(Number)
  return monthFormatter.format(new Date(Date.UTC(year, month - 1 + offset, 1)))
}

export const MONTH_LABEL = monthLabel(0)
export const PREVIOUS_MONTH_LABEL = monthLabel(-1)
export const TODAY_LABEL = todayFormatter.format(FIXED_NOW)

let sequence = 0

/** A fresh, collision-free username for journeys that create accounts. */
export function uniqueUsername(prefix: string): string {
  sequence += 1
  return `${prefix}-${Date.now().toString(36)}-${sequence}`.slice(0, 150)
}
