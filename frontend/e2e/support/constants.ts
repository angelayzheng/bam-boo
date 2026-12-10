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

// Noon in the calendar's America/Toronto zone on the last fixed challenge date.
export const FIXED_NOW = new Date('2026-12-03T17:00:00.000Z')

let sequence = 0

/** A fresh, collision-free username for journeys that create accounts. */
export function uniqueUsername(prefix: string): string {
  sequence += 1
  return `${prefix}-${Date.now().toString(36)}-${sequence}`.slice(0, 150)
}
