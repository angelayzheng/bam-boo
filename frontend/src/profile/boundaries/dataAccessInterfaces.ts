import type { UserProfileProgressInput } from '../../entities/userProfileProgress'

export interface UserProfileData extends UserProfileProgressInput {
  userId: number
  username: string
  avatar: string
}

export interface ProfileGateway {
  loadProfile(userId: number, signal: AbortSignal): Promise<UserProfileData>
}

export interface AvatarUpdateResult {
  avatar: string
}

export type AvatarUpdateFailureReason =
  'unauthorized' | 'forbidden' | 'invalid' | 'failed'

export class AvatarUpdateError extends Error {
  readonly reason: AvatarUpdateFailureReason

  constructor(message: string, reason: AvatarUpdateFailureReason) {
    super(message)
    this.reason = reason
  }
}

export interface AvatarGateway {
  updateAvatar(
    username: string,
    avatarId: string,
    signal: AbortSignal,
  ): Promise<AvatarUpdateResult>
}
