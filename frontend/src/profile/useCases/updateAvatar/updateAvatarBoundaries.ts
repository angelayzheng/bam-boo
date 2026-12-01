import type { AvatarUpdateFailureReason } from '../../boundaries/dataAccessInterfaces.ts'

export interface UpdateAvatarInputData {
  username: string
  avatarId: string
  signal: AbortSignal
}

export type UpdateAvatarOutputData =
  | { status: 'ready'; avatar: string }
  | {
      status: 'error'
      reason: AvatarUpdateFailureReason
      message: string
    }

export interface UpdateAvatarInputBoundary {
  execute(input: UpdateAvatarInputData): Promise<void>
}

export interface UpdateAvatarOutputBoundary {
  present(output: UpdateAvatarOutputData): void
}
