import type { ChallengeSearchFilters } from '../boundaries/dataAccessInterfaces'

export const emptyChallengeSearchFilters: ChallengeSearchFilters = {
  name: '',
  category: '',
  date: '',
  difficulty: '',
}

// Keep values in sync with CHALLENGE_CATEGORIES in backend/challenges/domain/challenge.py
// and labels in ChallengeCategory in backend/challenges/models.py.
export const challengeCategoryOptions = [
  { value: 'work', label: 'Work' },
  { value: 'social', label: 'Social' },
  { value: 'family', label: 'Family' },
  { value: 'health', label: 'Health' },
  { value: 'emergency', label: 'Emergency' },
  { value: 'account', label: 'Account Help' },
  { value: 'other', label: 'Other' },
]

export interface ChallengeSearchViewModel {
  status: 'loading' | 'ready' | 'error'
  message: string
  challenges: {
    slug: string
    name: string
    dateLabel: string
    categoryLabel: string
    difficultyLabel: string
  }[]
}

export function initialChallengeSearchViewModel(): ChallengeSearchViewModel {
  return { status: 'loading', message: 'Loading challenges…', challenges: [] }
}
