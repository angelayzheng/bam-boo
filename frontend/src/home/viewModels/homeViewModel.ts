import type { ChallengeSummary } from '../../entities/types'
import {
  calendarToday,
  isPlayableStatus,
  monthOfDate,
} from '../../entities/calendarEntry.ts'
import { formatChallengeDate } from '../../viewModels/challengeDatePresenter.ts'
import type {
  AvatarCatalogViewModel,
  AvatarViewModel,
} from '../../viewModels/avatarViewModel.ts'
import { toAvatarViewModel } from '../../viewModels/avatarViewModel.ts'
import type { LeaderboardEntry } from '../boundaries/dataAccessInterfaces'
import type {
  CalendarDayStatus,
  CalendarEntry,
  CalendarMonth,
} from '../../entities/calendarEntry'

export const WEEKDAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']

export interface WeekdayStreakDay {
  day: string
  date: string
  count: number | null
}

const STREAK_WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']

export function toWeekdayStreakViewModel(
  countsByDate: Record<string, number> | null,
  todayIso: string,
): WeekdayStreakDay[] {
  const today = new Date(`${todayIso}T00:00:00Z`)
  const mondayOffset = (today.getUTCDay() + 6) % 7
  const monday = new Date(today)
  monday.setUTCDate(today.getUTCDate() - mondayOffset)

  return STREAK_WEEKDAYS.map((day, index) => {
    const date = new Date(monday)
    date.setUTCDate(monday.getUTCDate() + index)
    const dateKey = date.toISOString().slice(0, 10)
    const count =
      countsByDate === null || dateKey > todayIso
        ? null
        : Math.min(Math.max(countsByDate[dateKey] ?? 0, 0), 5)
    return { day, date: dateKey, count }
  })
}

export interface HomeChallengeViewModel {
  name: string | null
  dateLabel: string
  available: boolean
}

export interface CalendarDay {
  key: string
  day: number | null
  date: string | null
  inMonth: boolean
  isToday: boolean
  isWeekend: boolean
  hasChallenge: boolean
  score: number | null
  missed: boolean
  status: CalendarDayStatus
  slug: string | null
  clickable: boolean
  label: string | undefined
}

export function toHomeChallengeViewModel(
  challenge: ChallengeSummary | null,
): HomeChallengeViewModel {
  return {
    name: challenge?.name ?? null,
    dateLabel: formatChallengeDate(calendarToday()),
    available: challenge !== null,
  }
}

export interface CalendarViewModel {
  status: 'ready' | 'error'
  monthLabel: string
  weekdays: string[]
  days: CalendarDay[]
  streak: number
  message: string
}

export function initialCalendarViewModel(
  referenceDate: string,
): CalendarViewModel {
  return toCalendarViewModelFromEntries(monthOfDate(referenceDate), [], 0)
}

function dayLabel(
  dateLabel: string,
  status: CalendarDayStatus,
  name: string | null,
  stars: number | null,
): string {
  if (!name) return dateLabel
  switch (status) {
    case 'available':
      return `Start ${name}, ${dateLabel}`
    case 'missed':
      return `Play ${name}, missed on ${dateLabel}`
    case 'completed':
      return `Replay ${name}, ${stars ?? 0} of 3 stars, ${dateLabel}`
    case 'upcoming':
      return `${name}, available on ${dateLabel}`
    case 'coming_soon':
      return `${name}, coming soon`
    default:
      return dateLabel
  }
}

export function toCalendarViewModelFromEntries(
  { year, month }: CalendarMonth,
  entries: CalendarEntry[],
  streak: number,
  status: 'ready' | 'error' = 'ready',
  message = '',
  todayIso: string = calendarToday(),
): CalendarViewModel {
  const monthIndex = month - 1
  const daysInMonth = new Date(year, month, 0).getDate()
  const startWeekday = new Date(year, monthIndex, 1).getDay()
  const cellCount = Math.ceil((startWeekday + daysInMonth) / 7) * 7
  const byDate = new Map(entries.map((entry) => [entry.date, entry]))
  const prefix = `${String(year).padStart(4, '0')}-${String(month).padStart(2, '0')}`

  const dateFormat = new Intl.DateTimeFormat('en-CA', {
    month: 'long',
    day: 'numeric',
  })

  const days: CalendarDay[] = Array.from({ length: cellCount }, (_, index) => {
    const dayNumber = index - startWeekday + 1
    const inMonth = dayNumber >= 1 && dayNumber <= daysInMonth
    const isWeekend = index % 7 === 0 || index % 7 === 6
    if (!inMonth) {
      return {
        key: `blank-${index}`,
        day: null,
        date: null,
        inMonth: false,
        isToday: false,
        isWeekend,
        hasChallenge: false,
        score: null,
        missed: false,
        status: 'none',
        slug: null,
        clickable: false,
        label: undefined,
      }
    }

    const date = `${prefix}-${String(dayNumber).padStart(2, '0')}`
    const entry = byDate.get(date)
    const status = entry?.status ?? 'none'
    const slug = entry?.challenge?.slug ?? null
    const stars = entry?.stars ?? null
    return {
      key: date,
      day: dayNumber,
      date,
      inMonth: true,
      isToday: date === todayIso,
      isWeekend,
      hasChallenge: Boolean(entry?.challenge),
      score: stars,
      missed: status === 'missed',
      status,
      slug,
      clickable: slug !== null && isPlayableStatus(status),
      label: dayLabel(
        dateFormat.format(new Date(year, monthIndex, dayNumber)),
        status,
        entry?.challenge?.name ?? null,
        stars,
      ),
    }
  })

  return {
    status,
    monthLabel: new Intl.DateTimeFormat('en-CA', {
      month: 'long',
      year: 'numeric',
    }).format(new Date(year, monthIndex, 1)),
    weekdays: [...WEEKDAYS],
    days,
    streak,
    message,
  }
}

interface LeaderboardEntryViewModel<Avatar> {
  rank: number
  name: string
  avatar: Avatar
  points: number
  isYou: boolean
}

export interface LeaderboardViewModel<Avatar = AvatarViewModel> {
  status: 'loading' | 'ready' | 'error'
  entries: LeaderboardEntryViewModel<Avatar>[]
  message: string
}

export function initialLeaderboardViewModel(): LeaderboardViewModel<string> {
  return { status: 'loading', entries: [], message: '' }
}

export function toLeaderboardViewModel(
  entries: LeaderboardEntry[],
  currentUserId: number | null,
): LeaderboardViewModel<string> {
  return {
    status: 'ready',
    message: '',
    entries: entries.map((entry, index) => ({
      rank: index + 1,
      name: entry.username,
      avatar: entry.avatar,
      points: entry.totalScore,
      isYou: entry.userId === currentUserId,
    })),
  }
}

export function errorLeaderboardViewModel(
  message: string,
): LeaderboardViewModel<string> {
  return { status: 'error', entries: [], message }
}

export function resolveLeaderboardAvatars(
  leaderboard: LeaderboardViewModel<string>,
  catalog: AvatarCatalogViewModel,
): LeaderboardViewModel {
  return {
    ...leaderboard,
    entries: leaderboard.entries.map((entry) => ({
      ...entry,
      avatar: toAvatarViewModel(entry.avatar, catalog),
    })),
  }
}

export function homeReferenceDate(_challenge: ChallengeSummary | null): string {
  return calendarToday()
}

export function dayClickHandler(
  day: CalendarDay,
  onSelectChallenge: (slug: string) => void,
): (() => void) | undefined {
  const slug = day.slug
  return day.clickable && slug ? () => onSelectChallenge(slug) : undefined
}
