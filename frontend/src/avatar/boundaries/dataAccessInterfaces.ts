export interface AvatarCatalogEntry {
  id: string
  label: string
  assetUrl: string
}

export interface AvatarCatalogFallback {
  label: string
  assetUrl: string
}

export interface AvatarCatalog {
  version: string
  defaultAvatarId: string
  avatars: AvatarCatalogEntry[]
  fallback: AvatarCatalogFallback
}

export type AvatarCatalogErrorReason = 'unavailable' | 'invalid'

export class AvatarCatalogError extends Error {
  readonly reason: AvatarCatalogErrorReason

  constructor(message: string, reason: AvatarCatalogErrorReason) {
    super(message)
    this.reason = reason
  }
}

export interface AvatarCatalogGateway {
  loadCatalog(signal: AbortSignal): Promise<AvatarCatalog>
}
