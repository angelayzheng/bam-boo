import type { AvatarCatalog } from '../../boundaries/dataAccessInterfaces.ts'

export interface LoadAvatarCatalogInputData {
  signal: AbortSignal
}

export type LoadAvatarCatalogOutputData =
  | { status: 'ready'; catalog: AvatarCatalog }
  | { status: 'error'; message: string }

export interface LoadAvatarCatalogInputBoundary {
  execute(input: LoadAvatarCatalogInputData): Promise<void>
}

export interface LoadAvatarCatalogOutputBoundary {
  present(output: LoadAvatarCatalogOutputData): void
}
