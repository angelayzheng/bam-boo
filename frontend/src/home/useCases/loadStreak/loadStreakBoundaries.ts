export interface LoadStreakInputData {
  username: string
  today: string
  signal: AbortSignal
}

export type LoadStreakOutputData =
  | {
      status: 'ready'
      username: string
      streak: number
      challengeDayCounts: Record<string, number>
    }
  | { status: 'error'; username: string; message: string }

export interface LoadStreakInputBoundary {
  execute(input: LoadStreakInputData): Promise<void>
}

export interface LoadStreakOutputBoundary {
  present(output: LoadStreakOutputData): void
}
