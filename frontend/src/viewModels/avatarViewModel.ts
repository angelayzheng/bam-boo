import type { AvatarCatalog } from '../avatar/boundaries/dataAccessInterfaces.ts'

export interface AvatarViewModel {
  id: string | null
  label: string
  assetUrl: string | null
}

export interface AvatarCatalogViewModel {
  status: 'loading' | 'ready' | 'error'
  version: string
  defaultAvatarId: string | null
  avatars: AvatarViewModel[]
  byId: Record<string, AvatarViewModel>
  fallback: AvatarViewModel
  message: string
}

export function initialAvatarCatalogViewModel(): AvatarCatalogViewModel {
  return {
    status: 'loading',
    version: '',
    defaultAvatarId: null,
    avatars: [],
    byId: {},
    fallback: { id: null, label: 'Default', assetUrl: null },
    message: '',
  }
}

export function toAvatarCatalogViewModel(
  catalog: AvatarCatalog,
): AvatarCatalogViewModel {
  const avatars = catalog.avatars.map((avatar) => ({
    id: avatar.id,
    label: avatar.label,
    assetUrl: avatar.assetUrl,
  }))
  return {
    status: 'ready',
    version: catalog.version,
    defaultAvatarId: catalog.defaultAvatarId,
    avatars,
    byId: Object.fromEntries(avatars.map((avatar) => [avatar.id, avatar])),
    fallback: {
      id: null,
      label: catalog.fallback.label,
      assetUrl: catalog.fallback.assetUrl,
    },
    message: '',
  }
}

export function errorAvatarCatalogViewModel(
  message: string,
): AvatarCatalogViewModel {
  return {
    ...initialAvatarCatalogViewModel(),
    status: 'error',
    message,
  }
}

export function toAvatarViewModel(
  avatarId: string | null | undefined,
  catalog: AvatarCatalogViewModel,
): AvatarViewModel {
  if (!avatarId) return catalog.fallback
  if (catalog.status === 'ready') {
    return catalog.byId[avatarId] ?? catalog.fallback
  }
  return {
    id: avatarId,
    label: catalog.fallback.label,
    assetUrl: null,
  }
}

export function toAvatarOptionsViewModel(
  catalog: AvatarCatalogViewModel,
): AvatarViewModel[] {
  return catalog.avatars
}
