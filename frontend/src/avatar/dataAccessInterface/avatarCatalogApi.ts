import {
  AvatarCatalogError,
  type AvatarCatalog,
  type AvatarCatalogEntry,
  type AvatarCatalogFallback,
  type AvatarCatalogGateway,
} from '../boundaries/dataAccessInterfaces.ts'
import { readResponse } from '../../dataAccessInterface/httpClient.ts'

const catalogPath = '/api/users/avatars/'
const fallbackMessage = 'Could not load the avatar catalog.'

function parseEntry(value: unknown): AvatarCatalogEntry {
  if (typeof value !== 'object' || value === null) {
    throw new AvatarCatalogError(
      'The avatar catalog returned an unexpected format.',
      'invalid',
    )
  }
  const record = value as {
    id?: unknown
    label?: unknown
    asset_url?: unknown
  }
  if (
    typeof record.id !== 'string' ||
    !record.id ||
    typeof record.label !== 'string' ||
    !record.label ||
    typeof record.asset_url !== 'string' ||
    !record.asset_url
  ) {
    throw new AvatarCatalogError(
      'The avatar catalog returned an unexpected format.',
      'invalid',
    )
  }
  return {
    id: record.id,
    label: record.label,
    assetUrl: record.asset_url,
  }
}

function parseFallback(value: unknown): AvatarCatalogFallback {
  if (typeof value !== 'object' || value === null) {
    throw new AvatarCatalogError(
      'The avatar catalog returned an unexpected format.',
      'invalid',
    )
  }
  const record = value as { label?: unknown; asset_url?: unknown }
  if (
    typeof record.label !== 'string' ||
    !record.label ||
    typeof record.asset_url !== 'string' ||
    !record.asset_url
  ) {
    throw new AvatarCatalogError(
      'The avatar catalog returned an unexpected format.',
      'invalid',
    )
  }
  return { label: record.label, assetUrl: record.asset_url }
}

function parseCatalog(value: unknown): AvatarCatalog {
  if (typeof value !== 'object' || value === null) {
    throw new AvatarCatalogError(
      'The avatar catalog returned an unexpected format.',
      'invalid',
    )
  }
  const record = value as {
    version?: unknown
    default?: unknown
    avatars?: unknown
    fallback?: unknown
  }
  if (
    typeof record.version !== 'string' ||
    !record.version ||
    typeof record.default !== 'string' ||
    !Array.isArray(record.avatars) ||
    record.avatars.length === 0
  ) {
    throw new AvatarCatalogError(
      'The avatar catalog returned an unexpected format.',
      'invalid',
    )
  }
  const avatars = record.avatars.map(parseEntry)
  const ids = new Set(avatars.map((avatar) => avatar.id))
  if (ids.size !== avatars.length || !ids.has(record.default)) {
    throw new AvatarCatalogError(
      'The avatar catalog returned an unexpected format.',
      'invalid',
    )
  }
  return {
    version: record.version,
    defaultAvatarId: record.default,
    avatars,
    fallback: parseFallback(record.fallback),
  }
}

async function loadCatalog(signal: AbortSignal): Promise<AvatarCatalog> {
  if (signal.aborted) {
    throw new DOMException('The avatar request was cancelled.', 'AbortError')
  }
  try {
    const response = await fetch(catalogPath, {
      credentials: 'same-origin',
      signal,
    })
    const data = await readResponse<unknown>(response, fallbackMessage)
    return parseCatalog(data)
  } catch (error) {
    if (error instanceof AvatarCatalogError) throw error
    if (error instanceof Error && error.name === 'AbortError') throw error
    throw new AvatarCatalogError(fallbackMessage, 'unavailable')
  }
}

export const avatarCatalogApi: AvatarCatalogGateway = {
  loadCatalog,
}
