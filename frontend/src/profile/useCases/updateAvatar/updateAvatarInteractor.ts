import type { AvatarGateway } from '../../boundaries/dataAccessInterfaces.ts'
import { AvatarUpdateError } from '../../boundaries/dataAccessInterfaces.ts'
import type {
  UpdateAvatarInputBoundary,
  UpdateAvatarInputData,
  UpdateAvatarOutputBoundary,
} from './updateAvatarBoundaries.ts'

export class UpdateAvatarInteractor implements UpdateAvatarInputBoundary {
  private readonly gateway: AvatarGateway
  private readonly output: UpdateAvatarOutputBoundary

  constructor(gateway: AvatarGateway, output: UpdateAvatarOutputBoundary) {
    this.gateway = gateway
    this.output = output
  }

  async execute(input: UpdateAvatarInputData): Promise<void> {
    if (input.signal.aborted) return
    if (!input.avatarId) {
      this.output.present({
        status: 'error',
        reason: 'invalid',
        message: 'Choose an avatar to save.',
      })
      return
    }
    try {
      const result = await this.gateway.updateAvatar(
        input.username,
        input.avatarId,
        input.signal,
      )
      if (input.signal.aborted) return
      this.output.present({ status: 'ready', avatar: result.avatar })
    } catch (error) {
      if (input.signal.aborted) return
      this.output.present(
        error instanceof AvatarUpdateError
          ? {
              status: 'error',
              reason: error.reason,
              message: error.message,
            }
          : {
              status: 'error',
              reason: 'failed',
              message:
                error instanceof Error
                  ? error.message
                  : 'Could not save your avatar.',
            },
      )
    }
  }
}
