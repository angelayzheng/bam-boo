import type { ChallengeSearchGateway } from '../../boundaries/dataAccessInterfaces'
import type {
  SearchChallengesInputBoundary,
  SearchChallengesInputData,
  SearchChallengesOutputBoundary,
} from './searchChallengesBoundaries'

export class SearchChallengesInteractor implements SearchChallengesInputBoundary {
  private readonly gateway: ChallengeSearchGateway
  private readonly output: SearchChallengesOutputBoundary

  constructor(
    gateway: ChallengeSearchGateway,
    output: SearchChallengesOutputBoundary,
  ) {
    this.gateway = gateway
    this.output = output
  }

  async execute({ filters, signal }: SearchChallengesInputData): Promise<void> {
    if (signal.aborted) return
    this.output.present({ status: 'loading' })
    try {
      const challenges = await this.gateway.searchChallenges(filters, signal)
      if (signal.aborted) return
      this.output.present({ status: 'ready', challenges })
    } catch (error) {
      if (signal.aborted) return
      this.output.present({
        status: 'error',
        message:
          error instanceof Error ? error.message : 'Could not load challenges.',
      })
    }
  }
}
