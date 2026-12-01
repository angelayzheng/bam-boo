import { challengeDateLabel } from '../../../viewModels/challengeDatePresenter.ts'
import {
  challengeCategoryOptions,
  initialChallengeSearchViewModel,
} from '../../viewModels/challengeSearchViewModel.ts'
import type { ChallengeSearchViewModel } from '../../viewModels/challengeSearchViewModel'
import type {
  SearchChallengesOutputBoundary,
  SearchChallengesOutputData,
} from './searchChallengesBoundaries'

export class SearchChallengesPresenter implements SearchChallengesOutputBoundary {
  private readonly update: (viewModel: ChallengeSearchViewModel) => void

  constructor(update: (viewModel: ChallengeSearchViewModel) => void) {
    this.update = update
  }

  present(output: SearchChallengesOutputData): void {
    if (output.status === 'loading') {
      this.update(initialChallengeSearchViewModel())
      return
    }
    if (output.status === 'error') {
      this.update({ status: 'error', message: output.message, challenges: [] })
      return
    }
    const count = output.challenges.length
    this.update({
      status: 'ready',
      message:
        count === 0
          ? 'No challenges found. Try a different name or clear your filters.'
          : `${count} ${count === 1 ? 'challenge' : 'challenges'} found`,
      challenges: output.challenges.map((challenge) => ({
        slug: challenge.slug,
        name: challenge.name,
        dateLabel: challengeDateLabel(challenge),
        categoryLabel:
          challengeCategoryOptions.find(
            (option) => option.value === challenge.category,
          )?.label ?? challenge.category,
        difficultyLabel: `Difficulty ${challenge.difficulty} of 5`,
      })),
    })
  }
}
