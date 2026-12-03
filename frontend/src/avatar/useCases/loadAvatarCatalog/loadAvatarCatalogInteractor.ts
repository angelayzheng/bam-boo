import type { AvatarCatalogGateway } from '../../boundaries/dataAccessInterfaces.ts'
import type {
  LoadAvatarCatalogInputBoundary,
  LoadAvatarCatalogInputData,
  LoadAvatarCatalogOutputBoundary,
} from './loadAvatarCatalogBoundaries.ts'

export class LoadAvatarCatalogInteractor implements LoadAvatarCatalogInputBoundary {
  private readonly gateway: AvatarCatalogGateway
  private readonly output: LoadAvatarCatalogOutputBoundary

  constructor(
    gateway: AvatarCatalogGateway,
    output: LoadAvatarCatalogOutputBoundary,
  ) {
    this.gateway = gateway
    this.output = output
  }

  async execute(input: LoadAvatarCatalogInputData): Promise<void> {
    if (input.signal.aborted) return
    try {
      const catalog = await this.gateway.loadCatalog(input.signal)
      if (input.signal.aborted) return
      this.output.present({ status: 'ready', catalog })
    } catch (error) {
      if (input.signal.aborted) return
      this.output.present({
        status: 'error',
        message:
          error instanceof Error
            ? error.message
            : 'Could not load the avatar catalog.',
      })
    }
  }
}
