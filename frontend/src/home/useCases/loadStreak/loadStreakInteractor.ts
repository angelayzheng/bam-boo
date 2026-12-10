import { computeStreak } from '../../../entities/challengeStreak.ts'
import type { HomeProfileGateway } from '../../boundaries/dataAccessInterfaces'
import type {
  LoadStreakInputBoundary,
  LoadStreakInputData,
  LoadStreakOutputBoundary,
} from './loadStreakBoundaries'

export class LoadStreakInteractor implements LoadStreakInputBoundary {
  private readonly gateway: HomeProfileGateway
  private readonly output: LoadStreakOutputBoundary

  constructor(gateway: HomeProfileGateway, output: LoadStreakOutputBoundary) {
    this.gateway = gateway
    this.output = output
  }

  async execute(input: LoadStreakInputData): Promise<void> {
    if (input.signal.aborted) return
    try {
      const progress = await this.gateway.loadProgress(
        input.username,
        input.signal,
      )
      if (input.signal.aborted) return
      this.output.present({
        status: 'ready',
        username: input.username,
        streak: computeStreak(progress.challengeDays, input.today),
        challengeDayCounts: progress.challengeDayCounts,
      })
    } catch (error) {
      if (input.signal.aborted) return
      this.output.present({
        status: 'error',
        username: input.username,
        message:
          error instanceof Error
            ? error.message
            : 'Could not load your streak.',
      })
    }
  }
}
