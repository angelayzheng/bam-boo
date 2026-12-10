import type {
  LoadStreakOutputBoundary,
  LoadStreakOutputData,
} from './loadStreakBoundaries'

export interface StreakViewModel {
  username: string | null
  value: number
  challengeDayCounts: Record<string, number> | null
}

export class LoadStreakPresenter implements LoadStreakOutputBoundary {
  private readonly onChange: (viewModel: StreakViewModel) => void

  constructor(onChange: (viewModel: StreakViewModel) => void) {
    this.onChange = onChange
  }

  present(output: LoadStreakOutputData): void {
    // A failed load shows no streak rather than an error in the header.
    this.onChange({
      username: output.username,
      value: output.status === 'ready' ? output.streak : 0,
      challengeDayCounts:
        output.status === 'ready' ? output.challengeDayCounts : null,
    })
  }
}
